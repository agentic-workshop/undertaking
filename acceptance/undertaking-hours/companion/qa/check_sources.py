"""Exercise all embedded documents and the journey, source and location controls."""

import hashlib
import json
from pathlib import Path

from companion_browser import SENTINELS, browser_session


def verify_sources(page):
    """Visit each packet and original record using the same controls as the reader."""
    return page.evaluate(r"""async () => {
        const doc = document.querySelector('#sourceReader');
        const scroller = doc.querySelector('.sourceReaderViewport');
        const body = doc.querySelector('.sourceReaderDocument');
        const errors = [];
        const seen = new Set();
        const close = async (modal) => {
            const done = new Promise(resolve => modal.addEventListener('close',resolve,{once:true}));
            modal.close();
            await done;
        };
        let refs=0;
        async function visit(section) {
            for (const link of section.querySelectorAll('button[data-source]')) {
                const path = link.dataset.source;
                if (!Object.hasOwn(data.sources,path)) throw Error(path);
                link.focus({preventScroll:true});
                link.click();
                if (!doc.open || !body.querySelector('h1,h2') ||
                    !body.textContent.includes(data.sources[path].split('\n')[0].replace(/^#+ /,'').replaceAll('\x60','').slice(0,5))) errors.push([path,'heading']);
                if (body.querySelector('img,script,iframe,style,object,video,audio')) errors.push([path,'embedded object']);
                if (doc.scrollWidth>doc.clientWidth+1 || scroller.scrollWidth>scroller.clientWidth+1
                    || scroller.clientHeight<80) errors.push([path,'layout']);
                for (const anchor of body.querySelectorAll('a')) {
                    if (anchor.getAttribute('href')!=='#sourceReader' || !(anchor.dataset.source in data.sources)) errors.push([path,'reference']);
                    refs++;
                }
                seen.add(path);
                await close(doc);
                if (document.activeElement!==link) errors.push([path,'focus']);
            }
        }
        for (const key of Object.keys(features)) {
            open('feature',key,false);
            await visit(document.querySelector('#page'));
        }
        document.querySelector('.about').click();
        await visit(document.querySelector('#story'));
        await close(document.querySelector('#guide'));
        const expected=Object.keys(data.sources);
        if(expected.length!==139 || seen.size!==139)errors.push([expected.length,seen.size,'count']);
        return {width:innerWidth,read:seen.size,links:refs,errors};
    }""")


def main():
    with browser_session("sources", clock=False) as session:
        page = session.page
        page.goto((session.path.parent / "PLAY.html").as_uri())
        assert page.locator("a.book").count() == 1
        page.locator("a.book").click()
        page.wait_for_url(session.path.as_uri())
        page.locator("#jump").wait_for(state="visible")
        assert page.locator("#game iframe").count() == 0
        assert page.evaluate("Object.keys(data.sources).length") == 139
        # Content equality is checked independently of the renderer.
        raw = page.evaluate("data.sources")
        by_path = {}
        for key, article in raw.items():
            source = (Path.cwd() / key).resolve()
            assert source.is_relative_to(Path.cwd()) and source.is_file()
            assert source.read_text(encoding="utf-8") == article, key
            by_path[key] = hashlib.sha256(article.encode()).hexdigest()

        page.goto(session.path.as_uri() + "#feature/ONO-212")
        page.locator("#page [data-source]").first.wait_for(state="visible")
        page.locator("#page [data-source]").first.click()
        dialog = page.locator("#sourceReader")
        v = dialog.locator(".sourceReaderViewport")
        assert "ONO-212" in dialog.locator(".sourceReaderFile").inner_text()
        session.grab("packet")
        first = dialog.locator("a[data-source]").first
        first.scroll_into_view_if_needed()
        prior = v.evaluate("s=>s.scrollTop")
        path = first.get_attribute("data-source")
        first.click()
        assert dialog.locator(".sourceReaderFile").inner_text() == path
        dialog.locator(".sourceReaderControls button").first.click()
        assert abs(v.evaluate("s=>s.scrollTop") - prior) < 2
        assert first.evaluate("b=>b===document.activeElement")
        page.keyboard.press("b")
        dialog.wait_for(state="hidden")
        assert "ONO-212" in page.locator(".kicker").inner_text()
        for width, height in ((320, 568), (390, 844), (768, 920), (1440, 930)):
            session.at(width, height)
            page.eval_on_selector(
                "#page [data-source]:nth-child(2)",
                'b=>b.scrollIntoView({block:"center"})',
            )
            article = page.locator("#page [data-source]").last
            origin = page.locator("#reading").evaluate("n=>n.scrollTop")
            article.click()
            session.grab("evidence" + str(width))
            page.keyboard.press("Escape")
            dialog.wait_for(state="hidden")
            assert article.evaluate("b=>document.activeElement===b")
            assert abs(page.locator("#reading").evaluate("n=>n.scrollTop") - origin) < 2

        page.goto(session.path.as_uri() + "#choice/0")
        page.locator('[data-stop="market-exchange/local-offer"]').wait_for(
            state="visible"
        )
        page.goto(session.path.as_uri() + "#journey/depths-check/cold-workings")
        page.wait_for_function(
            "document.getElementById('cap')?.textContent==='Cold workings'"
        )
        assert not page.locator("#game iframe").count()
        page.locator("#replayKeys summary").click()
        page.locator("#keyPath kbd").first.wait_for(state="visible")
        page.locator("#reading").evaluate("n=>n.scrollTop=n.scrollHeight")
        page.locator(".linkset [data-go]").last.scroll_into_view_if_needed()
        start = page.locator("#reading").evaluate("n=>n.scrollTop")
        page.locator(".linkset [data-go]").last.click()
        page.locator("#back").click()
        assert page.locator("#cap").inner_text() == "Cold workings"
        assert page.locator("#replayKeys").evaluate("n=>n.open")
        assert abs(page.locator("#reading").evaluate("n=>n.scrollTop") - start) < 2
        rows = []
        for width, height in ((320, 568), (390, 844), (768, 920), (1440, 930)):
            session.at(width, height)
            data = verify_sources(page)
            print(width, data["read"], data["links"], data["errors"][:4], flush=True)
            rows.append(data)
        report = {
            "journal_sha256": hashlib.sha256(session.path.read_bytes()).hexdigest(),
            "documents": len(raw),
            "source_digests": by_path,
            "layouts": rows,
            "back_to_screen": True,
            "back_to_source": True,
            "anchors": True,
            "network": session.network,
            "errors": session.errors,
        }
        (session.output / "sources.json").write_text(
            json.dumps(report, indent=2) + "\n"
        )
        assert all(not row["errors"] for row in rows)
        assert (
            page.evaluate("storageTouches") == []
            and page.evaluate("testStorageSnapshot()") == SENTINELS
        )
        assert not session.errors and not session.network, (
            session.errors,
            session.network,
        )


if __name__ == "__main__":
    main()
