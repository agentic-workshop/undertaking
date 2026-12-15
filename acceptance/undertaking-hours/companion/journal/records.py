"""Read the accepted House of Hours packets and their offline primary evidence."""

import json
import re
from hashlib import sha256
from pathlib import Path

BUILD_ID = "undertaking-hours"
BUILD_REVISION = 6
FEATURE_IDS = tuple(f"ONO-{number}" for number in range(170, 239))
DEPENDENCY_COUNT = 333
HOST_PATH = re.compile(
    r"file://|/(?:Users|home|Volumes|(?:private/)?var/folders)/|"
    r"[A-Z]:[\\/](?:Users|Documents and Settings)[\\/]",
    re.IGNORECASE,
)
CONTROL_CHARACTER = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
EMAIL_ADDRESS = re.compile(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}", re.IGNORECASE)


def _relative_file(root, reference):
    path = Path(reference)
    if path.is_absolute() or path.as_posix() != reference or ".." in path.parts:
        raise ValueError(f"Expected a repository-relative file: {reference}")
    candidate = root / path
    if not candidate.resolve().is_relative_to(root) or not candidate.is_file():
        raise ValueError(f"Missing or out-of-tree repository file: {reference}")
    return candidate


def _source(root, reference, data):
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"Expected UTF-8 Markdown in {reference}") from error
    if (
        HOST_PATH.search(text)
        or CONTROL_CHARACTER.search(text)
        or EMAIL_ADDRESS.search(text)
        or str(root) in text
    ):
        raise ValueError(
            f"Local path, email address, or control character in {reference}"
        )
    return text


def _read_json(path):
    return json.loads(path.read_bytes())


def _introduced_in(root):
    builds_path = _relative_file(root, "dispatch/build-scopes.json")
    builds = [
        record
        for record in _read_json(builds_path)["builds"]
        if record["id"] == BUILD_ID
    ]
    if len(builds) != 1:
        raise ValueError(f"Expected one build scope for {BUILD_ID}")
    revisions = sorted(builds[0]["revisions"], key=lambda record: record["revision"])
    revisions = [record for record in revisions if record["revision"] <= BUILD_REVISION]
    if [record["revision"] for record in revisions] != list(
        range(1, BUILD_REVISION + 1)
    ):
        raise ValueError(
            f"Incomplete revision history for {BUILD_ID}@r{BUILD_REVISION}"
        )

    expected = set(FEATURE_IDS)
    introduced_in = {}
    for record in revisions:
        for member in record["members"]:
            if member in expected:
                introduced_in.setdefault(member, record["revision"])
    final_members = revisions[-1]["members"]
    if len(final_members) != len(expected) or set(final_members) != expected:
        raise ValueError(f"Unexpected members for {BUILD_ID}@r{BUILD_REVISION}")
    return introduced_in


def _only_file(root, directory, pattern):
    files = list((root / directory).glob(pattern))
    if len(files) != 1:
        raise ValueError(f"Expected one repository file matching {directory}/{pattern}")
    return files[0].relative_to(root).as_posix()


def _read_evidence(root, feature_id, title, declared):
    receipt_path = _only_file(root, "acceptance", f"{feature_id}-complete-*.json")
    receipt = _read_json(_relative_file(root, receipt_path))
    if (
        receipt.get("feature_id") != feature_id
        or receipt.get("title") != title
        or receipt.get("action") != "complete"
        or receipt.get("verdict") != "accepted"
    ):
        raise ValueError(
            f"Completion receipt does not accept {feature_id}: {receipt_path}"
        )
    evidence = sorted(receipt["evidence"])
    listed_artifacts = receipt["evidence_artifacts"]
    artifacts = {artifact["path"]: artifact for artifact in listed_artifacts}
    if (
        sorted(declared) != evidence
        or sorted(artifacts) != evidence
        or len(artifacts) != len(listed_artifacts)
    ):
        raise ValueError(
            f"Evidence references disagree for {feature_id}: {receipt_path}"
        )
    primary = next(
        (reference for reference in evidence if Path(reference).name == "README.md"),
        None,
    )
    if primary is None:
        raise ValueError(f"Missing primary evidence for {feature_id}: {receipt_path}")

    for reference in evidence:
        data = _relative_file(root, reference).read_bytes()
        artifact = artifacts[reference]
        if (
            len(data) != artifact["size_bytes"]
            or sha256(data).hexdigest() != artifact["sha256"]
        ):
            raise ValueError(
                f"Evidence bytes disagree with {receipt_path}: {reference}"
            )
        if reference == primary:
            primary_text = _source(root, reference, data)
    return primary, primary_text


def load(root: Path) -> tuple[dict, dict]:
    """Return feature data by ID and raw source Markdown by repository path."""
    root = root.resolve()
    revisions = _introduced_in(root)
    mapping = _read_json(Path(__file__).with_name("chronicle-feature-map.json"))
    if set(mapping) != set(FEATURE_IDS):
        raise ValueError(f"Journal mapping does not cover {BUILD_ID}@r{BUILD_REVISION}")

    features = {}
    sources = {}
    for feature_id in FEATURE_IDS:
        packet = _only_file(root, "FEATURES", f"{feature_id}-*.md")
        article = _source(root, packet, _relative_file(root, packet).read_bytes())
        header, *parts = re.split(
            r"^## (.+)\n", article.replace("\r\n", "\n"), flags=re.MULTILINE
        )
        sections = dict(zip(parts[::2], parts[1::2]))
        prefix = f"# {feature_id} "
        if (
            not header.startswith(prefix)
            or "Status: completed" not in header.splitlines()
        ):
            raise ValueError(f"Expected a completed packet for {feature_id}: {packet}")
        title = header.splitlines()[0].removeprefix(prefix).strip()
        try:
            brief = sections["Summary"].strip().replace("`", "")
            checks = sections["Acceptance Criteria"].strip().replace("`", "")
            dependency_note = sections["Dependency Notes"].strip()
            declared = sections["Execution Evidence"].strip().replace("`", "")
        except KeyError as error:
            raise ValueError(f"Missing {error.args[0]} in {packet}") from error

        dependency_match = re.search(
            r"^Depends on: *(.*)$", dependency_note, re.MULTILINE
        )
        if not dependency_match or not brief or not checks.startswith("- "):
            raise ValueError(
                f"Incomplete summary, criteria, or dependencies in {packet}"
            )
        dependencies = [item.strip() for item in dependency_match[1].split(",")]
        if len(dependencies) != len(set(dependencies)) or feature_id in dependencies:
            raise ValueError(f"Repeated or self-referential dependency in {packet}")

        evidence, evidence_text = _read_evidence(
            root,
            feature_id,
            title,
            [line.removeprefix("- ") for line in declared.splitlines()],
        )
        sources[packet] = article
        sources[evidence] = evidence_text
        features[feature_id] = dict(
            **mapping[feature_id],
            id=feature_id,
            title=title,
            requires=sorted(
                dependency for dependency in dependencies if dependency in revisions
            ),
            enables=[],
            brief=brief,
            checks=checks.removeprefix("- ").split("\n- "),
            packet=packet,
            evidence=evidence,
            rev=revisions[feature_id],
        )

    for feature_id, feature in features.items():
        for dependency in feature["requires"]:
            features[dependency]["enables"].append(feature_id)
    if (
        sum(len(feature["requires"]) for feature in features.values())
        != DEPENDENCY_COUNT
    ):
        raise ValueError(
            f"Expected {DEPENDENCY_COUNT} dependencies in {BUILD_ID}@r{BUILD_REVISION}"
        )
    return features, sources
