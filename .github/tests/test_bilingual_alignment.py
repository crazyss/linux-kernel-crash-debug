"""Check that the English skill files and their Chinese reading copies stay aligned.

English files are canonical (agents read them). Each has a Chinese mirror:
SKILL.md <-> SKILL_CN.md and references/<path>.md <-> references/zh/<path>.md.
Prose, headings, table cells and code comments may differ in language; structure,
commands, links and file references must not.

Run all checks:      python3 -I .github/tests/test_bilingual_alignment.py
Check one pair:      python3 -I .github/tests/test_bilingual_alignment.py --pair references/arch/x86_64.md
"""
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

SKILL = Path(__file__).resolve().parents[2] / 'skills/linux-kernel-crash-debug'
REFS = SKILL / 'references'
ZH = REFS / 'zh'
MAX_SKILL_LINES = 200
BANNER = '中文阅读版'
# Blocks of diagrams, sample output and error text may carry translated words; compare line counts only.
PROSE_LANGS = ('', 'text', 'txt')

FENCE = re.compile(r'^\s*(```+|~~~+)\s*([^\s`]*)')
HEADING = re.compile(r'^(#{1,6})\s+(.*?)\s*#*\s*$')
NUMBER = re.compile(r'^(\d+(?:\.\d+)*)\.?(?:\s|$)')
LIST_ITEM = re.compile(r'^\s*(?:[-*+]|\d+\.)\s+\S')
MD_LINK = re.compile(r'(?<!!)\[([^\]]*)\]\(([^)\s]+)\)')
PATH_REF = re.compile(r'`(references/[A-Za-z0-9_./-]+\.md)(#[^`]*)?`')


def english_files():
    files = [SKILL / 'SKILL.md']
    files += sorted(p for p in REFS.rglob('*.md') if ZH not in p.parents)
    return files


def mirror_of(en: Path) -> Path:
    if en == SKILL / 'SKILL.md':
        return SKILL / 'SKILL_CN.md'
    return ZH / en.relative_to(REFS)


def github_slug(text: str) -> str:
    text = re.sub(r'!?\[([^\]]*)\]\([^)]*\)', r'\1', text)
    text = text.replace('`', '').strip().lower()
    text = re.sub(r'[^\w\- ]', '', text)
    return text.replace(' ', '-')


def strip_comment(line: str) -> str:
    """Drop whole-line and trailing comments; keep immediates such as `#0x10`."""
    stripped = line.strip()
    if stripped.startswith('#') or stripped.startswith('//'):
        return ''
    line = re.sub(r'\s+#(?:\s.*)?$', '', line)
    line = re.sub(r'\s+//.*$', '', line)
    return line.strip()


class Doc:
    """Structure extracted from one Markdown file."""

    def __init__(self, path: Path):
        self.path = path
        text = path.read_text(encoding='utf-8')
        if text.startswith('---\n'):
            text = text.split('---\n', 2)[2]
        self.headings = []      # (level, number or None, text)
        self.codeblocks = []    # (lang, [non-comment lines])
        self.tables = []        # (rows, cols)
        self.list_items = 0
        self.links = []         # (target, line number)
        self.refs = []          # (path, anchor)
        self.banner = None
        in_code, fence, block, table = False, '', None, []
        for number, line in enumerate(text.splitlines(), 1):
            match = FENCE.match(line)
            if in_code:
                if match and match.group(1).startswith(fence[0]) and len(match.group(1)) >= len(fence):
                    self.codeblocks.append((block[0], [x for x in block[1:] if x]))
                    in_code = False
                else:
                    block.append(strip_comment(line))
                continue
            if match:
                self._close_table(table)
                table = []
                in_code, fence, block = True, match.group(1), [match.group(2).lower()]
                continue
            if BANNER in line and line.startswith('>') and self.banner is None:
                self.banner = line
                continue
            if line.lstrip().startswith('|'):
                table.append(line)
            else:
                self._close_table(table)
                table = []
            heading = HEADING.match(line)
            if heading:
                number_match = NUMBER.match(heading.group(2))
                self.headings.append((len(heading.group(1)), number_match.group(1) if number_match else None,
                                      heading.group(2)))
            elif LIST_ITEM.match(line):
                self.list_items += 1
            for link in MD_LINK.finditer(line):
                self.links.append((link.group(2), number))
            for ref in PATH_REF.finditer(line):
                self.refs.append((ref.group(1), ref.group(2) or ''))
        self._close_table(table)
        slugs, seen = set(), Counter()
        for _, _, heading_text in self.headings:
            slug = github_slug(heading_text)
            slugs.add(slug if not seen[slug] else f'{slug}-{seen[slug]}')
            seen[slug] += 1
        self.slugs = slugs

    def _close_table(self, rows):
        if not rows:
            return
        columns = len(re.split(r'(?<!\\)\|', rows[0].strip().strip('|')))
        self.tables.append((len(rows), columns))


def unzh(path: str) -> str:
    return path.replace('references/zh/', 'references/', 1)


def compare_pair(en_path: Path, zh_path: Path) -> list:
    if not zh_path.is_file():
        return [f'missing Chinese mirror {zh_path.relative_to(SKILL)}']
    en, zh = Doc(en_path), Doc(zh_path)
    problems = []

    if [(l, n) for l, n, _ in en.headings] != [(l, n) for l, n, _ in zh.headings]:
        en_seq = [(l, n) for l, n, _ in en.headings]
        zh_seq = [(l, n) for l, n, _ in zh.headings]
        first = next((i for i, (a, b) in enumerate(zip(en_seq, zh_seq)) if a != b), min(len(en_seq), len(zh_seq)))
        problems.append(f'heading structure differs ({len(en_seq)} vs {len(zh_seq)}); first mismatch at heading #{first + 1}: '
                        f'en={en.headings[first][2] if first < len(en.headings) else None!r} '
                        f'zh={zh.headings[first][2] if first < len(zh.headings) else None!r}')

    if len(en.codeblocks) != len(zh.codeblocks):
        problems.append(f'code block count differs ({len(en.codeblocks)} vs {len(zh.codeblocks)})')
    else:
        for index, ((en_lang, en_lines), (zh_lang, zh_lines)) in enumerate(zip(en.codeblocks, zh.codeblocks), 1):
            if en_lang != zh_lang:
                problems.append(f'code block #{index}: language {en_lang!r} vs {zh_lang!r}')
            if en_lang in PROSE_LANGS:
                if len(en_lines) != len(zh_lines):
                    problems.append(f'code block #{index}: diagram/text line count differs ({len(en_lines)} vs {len(zh_lines)})')
            elif en_lines != zh_lines:
                diff = next((i for i, (a, b) in enumerate(zip(en_lines, zh_lines)) if a != b), min(len(en_lines), len(zh_lines)))
                problems.append(f'code block #{index}: command lines differ at line {diff + 1}: '
                                f'en={en_lines[diff] if diff < len(en_lines) else None!r} '
                                f'zh={zh_lines[diff] if diff < len(zh_lines) else None!r}')

    if en.tables != zh.tables:
        problems.append(f'table shapes (rows, cols) differ: {en.tables} vs {zh.tables}')
    if en.list_items != zh.list_items:
        problems.append(f'list item count differs ({en.list_items} vs {zh.list_items})')

    en_external = Counter(t for t, _ in en.links if t.startswith(('http://', 'https://', 'mailto:')))
    zh_external = Counter(t for t, _ in zh.links if t.startswith(('http://', 'https://', 'mailto:')))
    if en_external != zh_external:
        problems.append('external links differ: only in en %s; only in zh %s'
                        % (sorted((en_external - zh_external).elements())[:5], sorted((zh_external - en_external).elements())[:5]))

    for doc, is_zh in ((en, False), (zh, True)):
        label = 'zh' if is_zh else 'en'
        for target, number in doc.links:
            if target.startswith(('http://', 'https://', 'mailto:')):
                continue
            file_part, _, anchor = target.partition('#')
            resolved = doc.path if not file_part else (doc.path.parent / file_part).resolve()
            if not resolved.is_file():
                problems.append(f'{label} line {number}: link target missing: {target}')
                continue
            if anchor and anchor not in Doc(resolved).slugs:
                problems.append(f'{label} line {number}: anchor not found: {target}')
            if file_part:
                in_zh = resolved == SKILL / 'SKILL_CN.md' or ZH in resolved.parents
                if in_zh != is_zh:
                    problems.append(f'{label} line {number}: link crosses languages: {target}')

    for doc, is_zh in ((en, False), (zh, True)):
        label = 'zh' if is_zh else 'en'
        for ref, anchor in doc.refs:
            target = SKILL / ref
            if not target.is_file():
                problems.append(f'{label}: referenced file missing: {ref}')
                continue
            if is_zh != (ZH in target.parents):
                problems.append(f'{label}: reference crosses languages: {ref}')
            if anchor and anchor[1:] not in Doc(target).slugs:
                problems.append(f'{label}: anchor not found: {ref}{anchor}')
    en_refs = Counter((p, a) for p, a in en.refs)
    zh_refs = Counter((unzh(p), a) for p, a in zh.refs)
    if Counter(p for p, _ in en_refs.elements()) != Counter(p for p, _ in zh_refs.elements()):
        problems.append('referenced file paths differ: only in en %s; only in zh %s'
                        % (sorted((Counter(p for p, _ in en_refs.elements()) - Counter(p for p, _ in zh_refs.elements())).elements()),
                           sorted((Counter(p for p, _ in zh_refs.elements()) - Counter(p for p, _ in en_refs.elements())).elements())))

    if zh_path.parent == ZH or ZH in zh_path.parents:
        expected = en_path.relative_to(SKILL).as_posix()
        if zh.banner is None:
            problems.append(f'zh file lacks the "{BANNER}" banner line')
        elif f'`{expected}`' not in zh.banner:
            problems.append(f'zh banner must name the English file `{expected}`')
    return problems


class BilingualAlignment(unittest.TestCase):
    def test_standalone_archives_include_native_dispatch_and_child_briefs(self):
        """Exercise the installed files without any host-specific agent directories."""
        packager = Path(__file__).resolve().parents[1] / 'package-skill.py'
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, '-I', str(packager), tmp], cwd=tmp,
                           check=True, stdout=subprocess.DEVNULL)
            packages = sorted(Path(tmp).iterdir())
            self.assertEqual([p.suffix for p in packages], ['.zip', '.skill'])
            for package in packages:
                with self.subTest(package=package.name), ZipFile(package) as z:
                    prefix = package.stem + '/' if package.suffix == '.zip' else ''
                    self.assertIn(prefix + 'scripts/agent-crash.sh', z.namelist())
                    for entry, folder in [('SKILL.md', 'references/'),
                                          ('SKILL_CN.md', 'references/zh/')]:
                        guide = folder + 'parallel-analysis.md'
                        self.assertIn(guide, z.read(prefix + entry).decode())
                        dispatch = z.read(prefix + guide).decode().split('## 6.', 1)[0]
                        for tool in ['sessions_spawn', 'spawn_agent', 'Agent',
                                     'invoke_subagent', 'Qoder', 'general-purpose']:
                            self.assertIn(tool, dispatch)
                        self.assertNotIn('crash-evidence-collector', dispatch)
                        briefs = re.findall(r'```text\n(.*?)\n```', dispatch, re.S)
                        excerpt, wrapper = [b for b in briefs if 'MODE:' in b]
                        self.assertIn('MODE: EXCERPT', excerpt)
                        self.assertIn('Do not use tools', excerpt)
                        self.assertNotIn('VMCORE=', excerpt)
                        self.assertIn('MODE: WRAPPER', wrapper)
                        self.assertIn('scripts/agent-crash.sh', wrapper)
                        self.assertIn('8 wrapper calls', wrapper)
                        for brief in (excerpt, wrapper):
                            for field in ['LANE', 'DUMP QUALITY', 'FINDINGS',
                                          'NOT ESTABLISHED', 'GAPS', 'CONFIDENCE']:
                                self.assertIn(field, brief.upper())

    def test_live_tracing_recipes_are_scoped_and_operator_only(self):
        """Parse operator examples without running them or accessing tracefs."""
        for folder in (REFS, ZH):
            guide = (folder / 'debug-tools-guide.md').read_text(encoding='utf-8')
            recipes = [block for block in re.findall(r'```bash\n(.*?)\n```', guide, re.S)
                       if '/tracing_on' in block or '/kprobe_events' in block]
            self.assertEqual(len(recipes), 3)
            for index, recipe in enumerate(recipes):
                with self.subTest(folder=folder, recipe=index):
                    subprocess.run(['bash', '-n'], input=recipe, text=True, check=True)
                    self.assertIn('OPERATOR-ONLY', recipe.splitlines()[0])
                    self.assertLess(recipe.index('|| exit 2'), recipe.index('mkdir "$inst"'))
                    self.assertLess(recipe.index('trap cleanup EXIT'), recipe.index('> "$inst/tracing_on"\n'))
                    self.assertIn('rmdir "$inst" || failed=1', recipe)
                    self.assertIn('Cleanup incomplete', recipe)
                    self.assertIn('exit 1', recipe)
                    self.assertNotIn('|| :', recipe)
            probe = next(r for r in recipes if '/kprobe_events' in r)
            self.assertIn('if (( probe_created ))', probe)
            self.assertLess(probe.index('esac'), probe.index('probe_created=1'))
            window = next(r for r in recipes if 'sched_switch' in r)
            self.assertIn("target_pid='<target_pid>'", window)
            self.assertIn('prev_pid == %s || next_pid == %s', window)
            for event in ('sched_switch', 'sched_process_exit'):
                self.assertLess(window.index(event + '/filter'), window.index(event + '/enable'))
            self.assertIn('if (( trigger_created ))', window)

    def test_parallel_guides_ship_the_project_qoder_role(self):
        # The portable skill includes a copyable role, never an active host config.
        role = SKILL.parents[1] / '.qoder/agents/crash-evidence-collector.md'
        definition = role.read_text(encoding='utf-8').strip()
        self.assertTrue(definition.startswith('---\nname: crash-evidence-collector\n'))
        self.assertIn('\ntools: Bash\n---\n', definition)
        self.assertFalse((SKILL / '.qoder').exists())
        for path in (REFS / 'parallel-analysis.md', ZH / 'parallel-analysis.md'):
            with self.subTest(path=path):
                guide = path.read_text(encoding='utf-8')
                section = guide.split('### Qoder CLI / IDE\n', 1)[-1].split('\n### ', 1)[0]
                self.assertIn('```markdown\n' + definition + '\n```', section)
                self.assertIn('`@crash-evidence-collector`', section)
                self.assertIn('`/crash-evidence-collector`', section)

    def test_every_english_file_has_a_clean_mirror(self):
        for en in english_files():
            with self.subTest(file=en.relative_to(SKILL).as_posix()):
                problems = compare_pair(en, mirror_of(en))
                self.assertEqual(problems, [], '\n' + '\n'.join(problems))

    def test_no_orphan_chinese_files(self):
        expected = {mirror_of(en) for en in english_files()}
        actual = {SKILL / 'SKILL_CN.md'} | set(ZH.rglob('*.md'))
        self.assertEqual(sorted(p.relative_to(SKILL).as_posix() for p in actual - expected), [])

    def test_manifest_versions_match(self):
        versions = []
        for name in ('SKILL.md', 'SKILL_CN.md'):
            match = re.search(r'^metadata:\n  version: "(\d+\.\d+\.\d+)"$', (SKILL / name).read_text(encoding='utf-8'), re.M)
            self.assertIsNotNone(match, name)
            versions.append(match.group(1))
        self.assertEqual(versions[0], versions[1])

    def test_top_level_stays_small(self):
        lines = len((SKILL / 'SKILL.md').read_text(encoding='utf-8').splitlines())
        self.assertLessEqual(lines, MAX_SKILL_LINES, 'SKILL.md grew past the progressive-loading budget; move detail into references/')

    def test_entry_points_route_to_every_reference(self):
        english = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        chinese = (SKILL / 'SKILL_CN.md').read_text(encoding='utf-8')
        for en in english_files()[1:]:
            rel = en.relative_to(SKILL).as_posix()
            with self.subTest(reference=rel):
                self.assertTrue(rel in english, f'SKILL.md has no route to {rel}')
                zh_rel = rel.replace('references/', 'references/zh/', 1)
                self.assertTrue(zh_rel in chinese, f'SKILL_CN.md has no route to {zh_rel}')


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--pair':
        failed = False
        for argument in sys.argv[2:]:
            en = SKILL / argument
            problems = compare_pair(en, mirror_of(en))
            print(f'{argument}: ' + ('OK' if not problems else f'{len(problems)} problem(s)'))
            for problem in problems:
                print(f'  - {problem}')
            failed = failed or bool(problems)
        sys.exit(1 if failed else 0)
    unittest.main()
