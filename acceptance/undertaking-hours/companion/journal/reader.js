;(() => {
  const sources = data.sources ?? {};
  const hasSource = path => Object.hasOwn(sources, path) && typeof sources[path] === 'string';
  const element = (tag, cls, value) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (value !== undefined) node.textContent = value;
    return node;
  };

  const dialog = element('dialog');
  dialog.id = 'sourceReader';
  dialog.setAttribute('aria-labelledby', 'sourceReaderLabel');
  const toolbar = element('form', 'sourceReaderToolbar');
  toolbar.method = 'dialog';
  const label = element('h2', 'sourceReaderLabel', 'Source reader');
  label.id = 'sourceReaderLabel';
  const file = element('p', 'sourceReaderFile');
  const info = element('div', 'sourceReaderInfo');
  info.append(label, file);
  const controls = element('div', 'sourceReaderControls');
  const back = element('button', '', '← Source back');
  back.type = 'button';
  const close = element('button', '', 'Close');
  close.setAttribute('aria-label', 'Close source reader');
  controls.append(back, close);
  toolbar.append(info, controls);
  const viewport = element('div', 'sourceReaderViewport');
  viewport.tabIndex = 0;
  viewport.setAttribute('role', 'region');
  viewport.setAttribute('aria-labelledby', 'sourceReaderLabel');
  const article = element('article', 'sourceReaderDocument');
  viewport.append(article);
  dialog.append(toolbar, viewport);
  document.body.append(dialog);

  let opener;
  let current;
  const history = [];
  const origin = 'https://journal.invalid/';
  const decode = value => {
    try { return decodeURIComponent(value); }
    catch { return value; }
  };

  function resolveLink(path, target) {
    if (/^(?:[a-z][a-z\d+.-]*:|\/\/|\\)/i.test(target)) return null;
    const base = origin + path.split('/').map(encodeURIComponent).join('/');
    const url = new URL(target, base);
    const targetPath = decode(url.pathname.slice(1));
    return url.origin === new URL(origin).origin && hasSource(targetPath)
      ? { path: targetPath, anchor: decode(url.hash.slice(1)) }
      : null;
  }

  function reference(path, labelText, target, image = false) {
    const location = image ? null : resolveLink(path, target);
    const node = element(location ? 'a' : 'span', location ? 'sourceReaderLink' : 'sourceReaderReference');
    if (location) {
      node.href = '#sourceReader';
      node.dataset.source = location.path;
      if (location.anchor) node.dataset.sourceAnchor = location.anchor;
    } else {
      node.title = target;
    }
    if (image) node.textContent = labelText || target;
    else inline(node, labelText, path, false);
    return node;
  }

  function inline(parent, value, path, allowLinks = true) {
    const tokens = /(`+)(.+?)\1|(!?)\[((?:[^\[\]\n]|\[[^\]\n]*\])*)\]\(((?:[^()\n]|\([^()\n]*\))+)\)|\*\*([^*\n]+)\*\*|(?<!\w)\*([^*\n]+)\*|\\([\\`*_[\]()|])/g;
    let offset = 0;
    for (const match of value.matchAll(tokens)) {
      parent.append(value.slice(offset, match.index));
      if (match[1]) parent.append(element('code', '', match[2]));
      else if (match[5] && allowLinks) parent.append(reference(path, match[4], match[5].trim(), match[3] === '!'));
      else if (match[6] || match[7]) inline(parent.appendChild(element(match[6] ? 'strong' : 'em')), match[6] || match[7], path, allowLinks);
      else parent.append(match[8] || match[0]);
      offset = match.index + match[0].length;
    }
    parent.append(value.slice(offset));
  }

  const heading = /^ {0,3}(#{1,6})\s+(.+?)\s*#*\s*$/;
  const fence = /^ {0,3}(`{3,}|~{3,})(.*)$/;
  const listItem = /^ {0,3}([-+*]|\d+[.)])\s+(.+)$/;
  const rule = /^ {0,3}(?:(?:-\s*){3,}|(?:\*\s*){3,}|(?:_\s*){3,})$/;
  const quote = /^ {0,3}> ?/;
  const summaryLine = /^<summary>(.*)<\/summary>$/i;
  const tableCells = line => (line.trim().replace(/^\||(?<!\\)\|$/g, '')
    .match(/(?:\\.|[^|])+/g) ?? []).map(cell => cell.trim());
  const tableRule = line => /^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(line ?? '');

  function table(lines, index, parent, path) {
    const scroller = element('div', 'sourceReaderTable');
    scroller.tabIndex = 0;
    scroller.setAttribute('role', 'region');
    scroller.setAttribute('aria-label', 'Evidence table');
    const tableNode = element('table');
    scroller.append(tableNode);
    const header = tableNode.createTHead().insertRow();
    const headings = tableCells(lines[index]);
    for (const text of headings) {
      const th = element('th');
      th.scope = 'col';
      inline(th, text, path);
      header.append(th);
    }
    const body = tableNode.createTBody();
    index += 2;
    while (/^\s*\|/.test(lines[index] ?? '')) {
      const row = body.insertRow();
      const cells = tableCells(lines[index++]);
      headings.forEach((_, column) => inline(row.insertCell(), cells[column] ?? '', path));
    }
    parent.append(scroller);
    return index;
  }

  function renderBlocks(lines, parent, path, anchors) {
    const startsBlock = index => {
      const line = lines[index];
      return !line.trim() || heading.test(line) || fence.test(line) || listItem.test(line)
        || rule.test(line) || quote.test(line) || /^<details>$/i.test(line.trim())
        || (line.includes('|') && tableRule(lines[index + 1]));
    };
    for (let i = 0; i < lines.length;) {
      const line = lines[i++];
      if (!line.trim()) continue;

      const title = heading.exec(line);
      const openingFence = fence.exec(line);
      const item = listItem.exec(line);
      const detailSummary = /^<details>$/i.test(line.trim()) && summaryLine.exec(lines[i]?.trim() ?? '');
      if (title) {
        const node = element('h' + title[1].length);
        node.tabIndex = -1;
        inline(node, title[2], path);
        const slug = node.textContent.toLowerCase().replace(/[^\p{L}\p{N} _-]/gu, '').replace(/ /g, '-');
        let anchor = slug;
        for (let suffix = 1; anchors.has(anchor); suffix++) anchor = slug + '-' + suffix;
        anchors.set(anchor, node);
        parent.append(node);
      } else if (openingFence) {
        const closeFence = new RegExp('^ {0,3}' + openingFence[1][0] + '{' + openingFence[1].length + ',}\\s*$');
        const code = [];
        while (i < lines.length && !closeFence.test(lines[i])) code.push(lines[i++]);
        if (i < lines.length) i++;
        const pre = element('pre');
        pre.tabIndex = 0;
        pre.append(element('code', '', code.join('\n')));
        parent.append(pre);
      } else if (detailSummary) {
        const details = element('details');
        inline(details.appendChild(element('summary')), detailSummary[1], path);
        i++;
        const contentStart = i;
        while (i < lines.length && !/^<\/details>$/i.test(lines[i].trim())) i++;
        renderBlocks(lines.slice(contentStart, i), details, path, anchors);
        if (i < lines.length) i++;
        parent.append(details);
      } else if (quote.test(line)) {
        const quoted = [line.replace(quote, '')];
        while (i < lines.length && quote.test(lines[i])) quoted.push(lines[i++].replace(quote, ''));
        const block = parent.appendChild(element('blockquote'));
        renderBlocks(quoted, block, path, anchors);
      } else if (rule.test(line)) {
        parent.append(element('hr'));
      } else if (line.includes('|') && tableRule(lines[i])) {
        i = table(lines, i - 1, parent, path);
      } else if (item) {
        const ordered = /^\d/.test(item[1]);
        const list = element(ordered ? 'ol' : 'ul');
        if (ordered) list.start = parseInt(item[1], 10);
        let entry = item;
        while (entry && /^\d/.test(entry[1]) === ordered) {
          const li = list.appendChild(element('li'));
          const content = [entry[2]];
          while (i < lines.length && /^ {2,}\S/.test(lines[i]) && !startsBlock(i)) content.push(lines[i++].trim());
          const text = content.join(' ');
          if (hasSource(text)) li.append(reference(path, text, '/' + text));
          else inline(li, text, path);
          entry = listItem.exec(lines[i] ?? '');
          if (entry && /^\d/.test(entry[1]) === ordered) i++;
        }
        parent.append(list);
      } else {
        const linesOfText = [line];
        while (i < lines.length && !startsBlock(i)) linesOfText.push(lines[i++]);
        const metadata = /^Status:/.test(line) && linesOfText.every(text => /^[\w ]+:/u.test(text));
        const paragraph = parent.appendChild(element('p', metadata ? 'sourceReaderMetadata' : ''));
        inline(paragraph, linesOfText.join(metadata ? '\n' : ' '), path);
      }
    }
  }

  function focusAt(anchor) {
    const heading = current.anchors.get(anchor);
    if (heading) {
      for (let node = heading.parentElement; node && node !== article; node = node.parentElement) {
        if (node.tagName === 'DETAILS') node.open = true;
      }
      heading.scrollIntoView({ block: 'start' });
      heading.focus({ preventScroll: true });
    } else {
      viewport.scrollTop = 0;
      (article.querySelector('h1, h2') ?? viewport).focus({ preventScroll: true });
    }
  }

  function show(path, anchor, trigger) {
    if (!dialog.open) {
      opener = {
        trigger,
        scrollContainer: trigger.closest('#reading, #guide, #list'),
        windowX: window.scrollX,
        windowY: window.scrollY
      };
      opener.top = opener.scrollContainer?.scrollTop;
      history.length = 0;
    } else {
      history.push({
        ...current,
        nodes: [...article.childNodes],
        top: viewport.scrollTop,
        trigger
      });
    }

    current = { path, anchors: new Map() };
    article.replaceChildren();
    if (hasSource(path)) renderBlocks(sources[path].split(/\r?\n/), article, path, current.anchors);
    else article.append(element('p', '', 'This source is unavailable in the offline journal.'));
    file.textContent = path;
    back.hidden = history.length === 0;
    if (!dialog.open) dialog.showModal();
    focusAt(anchor);
  }

  back.addEventListener('click', () => {
    const previous = history.pop();
    if (!previous) return;
    current = { path: previous.path, anchors: previous.anchors };
    article.replaceChildren(...previous.nodes);
    file.textContent = previous.path;
    back.hidden = history.length === 0;
    previous.trigger.focus({ preventScroll: true });
    viewport.scrollTop = previous.top;
  });

  document.addEventListener('click', event => {
    const trigger = event.target.closest?.('[data-source]');
    if (!trigger || trigger.matches(':disabled')) return;
    event.preventDefault();
    show(trigger.dataset.source, trigger.dataset.sourceAnchor, trigger);
  });

  dialog.addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.isComposing) return;
    if (!['escape', 'b', 'x'].includes(event.key.toLowerCase())) return;
    event.preventDefault();
    event.stopPropagation();
    dialog.close();
  });

  dialog.addEventListener('close', () => {
    const { trigger, scrollContainer, top, windowX, windowY } = opener ?? {};
    opener = null;
    history.length = 0;
    if (trigger?.isConnected && !trigger.closest('dialog:not([open])')) trigger.focus({ preventScroll: true });
    if (scrollContainer) scrollContainer.scrollTop = top;
    if (windowX !== undefined) window.scrollTo(windowX, windowY);
  });
})();
