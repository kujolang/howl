#!/usr/bin/env python3
"""Filesystem/CLI regression gate; all writes belong to one temporary tree."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'bin/howl'


def run(root, *args, cli=CLI, timeout=None):
    return subprocess.run([str(cli), *args], cwd=root, text=True, capture_output=True, timeout=timeout)


def verify_manifest_file_types(root):
    # A timeout is a watchdog for a blocking FIFO open, not a latency budget.
    os.mkfifo(root / 'pipe.json')
    (root / 'directory.json').mkdir()
    (root / 'pipe-link.json').symlink_to(root / 'pipe.json')
    (root / 'directory-link.json').symlink_to(root / 'directory.json')
    for name in ('pipe.json', 'pipe-link.json', 'directory.json', 'directory-link.json'):
        for command in ('validate', 'render'):
            result = run(root, command, '--manifest', name, timeout=10)
            assert result.returncode == 1, (name, result.stdout, result.stderr)
            assert result.stdout == f'howl: manifest must be a regular file: {name}\n'
            assert result.stderr == ''
        assert not (root / 'dist').exists()
    (root / 'example.txt').write_text('example\n')
    manifest = {'cards': [{'id': 'example', 'title': 'Example', 'file': 'example.txt'}]}
    (root / 'regular.json').write_text(json.dumps(manifest))
    (root / 'regular-link.json').symlink_to(root / 'regular.json')
    for name in ('regular.json', 'regular-link.json'):
        result = run(root, 'validate', '--manifest', name, timeout=10)
        assert result.returncode == 0, (name, result.stdout, result.stderr)
    missing = run(root, 'validate', '--manifest', 'missing.json', timeout=10)
    assert missing.returncode == 1 and 'manifest not found:' in missing.stdout


def verify():
    with tempfile.TemporaryDirectory(prefix='howl-hardening-') as tmp:
        root = Path(tmp)
        verify_manifest_file_types(root)
        project = root / 'project'
        project.mkdir()
        (project / 'example.txt').write_text('example\n')
        card = {'id': 'example', 'title': 'Example', 'file': 'example.txt'}
        manifest = project / 'howl.json'

        def save(value):
            manifest.write_text(json.dumps({'cards': [value]}))

        def reject(*args):
            result = run(project, *args)
            assert result.returncode == 1, (args, result.returncode, result.stdout, result.stderr)
            assert 'howl:' in result.stdout + result.stderr, result
            return result

        save(card)
        (project / 'src').mkdir()
        (project / 'src/cli.kujo').write_text('export func main(argv) { print("SHADOWED"); return 0 }')
        result = run(project, 'validate')
        assert result.returncode == 0 and 'is valid' in result.stdout, result
        assert run(project, 'render').returncode == 0
        out = project / 'dist/howl'
        old = (out / 'example.md').read_bytes()
        (root / 'outside.txt').write_text('private sentinel')
        (project / 'escape.txt').symlink_to(root / 'outside.txt')
        for key in ('file', 'background_image', 'font_file'):
            save(dict(card, **{key: 'escape.txt'}))
            reject('validate')
            reject('render')
            assert (out / 'example.md').read_bytes() == old
        save(dict(card, file='.'))
        reject('validate')
        # Legitimate symlinks whose targets remain inside the manifest tree work.
        (project / 'inside.txt').symlink_to(project / 'example.txt')
        save(dict(card, file='inside.txt'))
        assert run(project, 'render').returncode == 0
        # index.html is the gallery, so the reserved card id must fail before writes.
        save(dict(card, id='index'))
        reject('validate')
        for prefix in ('\x00', '\x01', '\x08', '\x1f'):
            save(dict(card, url=prefix + 'javascript:alert(1)'))
            reject('validate')
        save(card)
        # A failed output must never print a success receipt or remove a directory.
        (out / 'example.md').unlink()
        (out / 'example.md').mkdir()
        (out / 'example.md/keep').write_text('keep')
        reject('render')
        assert (out / 'example.md/keep').read_text() == 'keep'
        (out / 'example.md/keep').unlink()
        (out / 'example.md').rmdir()
        (out / 'example.md').symlink_to(root / 'outside.txt')
        reject('render')
        assert (root / 'outside.txt').read_text() == 'private sentinel'
        (out / 'example.md').unlink()
        # Dangling symlinks are still symlinks, even when file_exists is false.
        # Preflight the last target before any earlier artifact can be changed.
        save(card)
        assert run(project, 'render').returncode == 0
        old_md = (out / 'example.md').read_bytes()
        (out / 'example.svg').unlink()
        missing = root / 'missing-target'
        (out / 'example.svg').symlink_to(missing)
        save(dict(card, title='Must not be written'))
        reject('render')
        assert (out / 'example.svg').is_symlink()
        assert not missing.exists()
        assert (out / 'example.md').read_bytes() == old_md
        (out / 'example.svg').unlink()
        # Forced init shares the output helper and must reject dangling links too.
        (project / 'examples').mkdir()
        starter = project / 'examples/clear-intent.kujo'
        starter.symlink_to(missing)
        before_manifest = manifest.read_bytes()
        reject('init', '--force')
        assert starter.is_symlink() and not missing.exists()
        assert manifest.read_bytes() == before_manifest
        starter.unlink()
        # Init must preflight its manifest before replacing a valid example.
        starter.write_text('custom example must survive')
        for kind in ('directory', 'symlink', 'dangling'):
            bad_manifest = project / 'blocked.json'
            if kind == 'directory':
                bad_manifest.mkdir()
            else:
                bad_manifest.symlink_to(root / ('outside.txt' if kind == 'symlink' else 'absent.json'))
            result = reject('init', '--force', '--manifest', 'blocked.json')
            assert starter.read_text() == 'custom example must survive', kind
            assert 'created ' not in result.stdout
            if kind == 'directory':
                bad_manifest.rmdir()
            else:
                assert bad_manifest.is_symlink()
                bad_manifest.unlink()
        assert (root / 'outside.txt').read_text() == 'private sentinel'
        assert not (root / 'absent.json').exists()
        # Atomic failures preserve the prior artifact; no success receipt leaks.
        save(card)
        assert run(project, 'render').returncode == 0
        old = (out / 'example.md').read_bytes()
        save(dict(card, title='Changed title'))
        if os.geteuid() != 0:
            out.chmod(0o555)
            try:
                result = reject('render')
                assert 'rendered ' not in result.stdout
                assert (out / 'example.md').read_bytes() == old
            finally:
                out.chmod(0o755)
        assert run(project, 'render').returncode == 0
        new = (out / 'example.md').read_bytes()
        save(card)
        # A concurrent reader sees complete old/new files throughout replacement.
        process = subprocess.Popen([str(CLI), 'render'], cwd=project, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        while process.poll() is None:
            assert (out / 'example.md').read_bytes() in (old, new)
        stdout, stderr = process.communicate()
        assert process.returncode == 0, (stdout, stderr)
        assert (out / 'example.md').read_bytes() == old
        assert not list(out.glob('.*.kujo-atomic-*.tmp'))
        # Markdown prose must stay text, and CR must not terminate a fence header.
        save(dict(card, title='[click](javascript:alert(1))', language='text\r<script>'))
        assert run(project, 'render').returncode == 0
        body = (out / 'example.md').read_bytes()
        assert b'[click](javascript:' not in body and b'\r' not in body
        (project / 'example.md').write_text('source must survive')
        save(dict(card, file='example.md'))
        reject('render', '--out', str(project))
        assert (project / 'example.md').read_text() == 'source must survive'
        assert not (project / 'example.html').exists()
        # The longest portable id leaves space for .html and the runtime's
        # atomic temporary filename. Invalid ids fail before any output.
        save(dict(card, id='a' * 197))
        result = reject('validate')
        assert 'at most 196 characters' in result.stdout
        save(dict(card, id='a' * 196))
        result = run(project, 'render', '--out', 'boundary')
        assert result.returncode == 0, (result.stdout, result.stderr)
        assert (project / 'boundary' / ('a' * 196 + '.html')).is_file()
        # Prose formatting must stay literal while fences adapt to source text.
        save(dict(card, notes='Text\n# heading\r1. ordered\n    indented\n~~~',
                  expected_output='α' * 60000 + ' ```` tail'))
        result = run(project, 'render', '--format', 'markdown', timeout=15)
        assert result.returncode == 0, (result.stdout, result.stderr)
        markdown = (out / 'example.md').read_text()
        for literal in ('\\# heading', '1\\. ordered', '&#32;   indented', '\\~~~'):
            assert literal in markdown, literal
        assert '\n`````text\n' in markdown
        # Metadata and HTML commands must not read unused binary assets.
        with (project / 'large.png').open('wb') as asset:
            asset.truncate(9 * 1024 * 1024)
        save(dict(card, variant='social', background_image='large.png'))
        for args in [('list',), ('caption', 'example'), ('show', 'example'), ('render', '--format', 'html')]:
            result = run(project, *args)
            assert result.returncode == 0, (args, result.stdout, result.stderr)
        reject('render', '--format', 'svg')
        # Standard SVG ignores both assets; transparent social SVG ignores only
        # its background. Every reference must still validate, even when unused.
        for extra in ({'font_file': 'large.png'}, {'variant': 'social', 'transparent': True}):
            save(dict(card, background_image='large.png', **extra))
            result = run(project, 'render', '--format', 'svg')
            assert result.returncode == 0, (result.stdout, result.stderr)
            body = (out / 'example.svg').read_text()
            assert 'data:image/' not in body and 'data:font/' not in body
        save(dict(card, variant='social', transparent=True, font_file='large.png'))
        reject('render', '--format', 'svg')
        save(dict(card, background_image='missing.png'))
        reject('render', '--format', 'svg')
        (project / 'invalid.txt').write_bytes(b'\xff')
        manifest.write_text(json.dumps({'cards': [card, dict(card, id='invalid', file='invalid.txt')]}))
        assert run(project, 'show', 'example').returncode == 0
        reject('show', 'invalid')
        # The documented PATH symlink installation preserves the caller's cwd.
        link = root / 'howl'
        link.symlink_to(CLI)
        save(card)
        result = run(project, 'validate', cli=link)
        assert result.returncode == 0, result.stderr
        # Every accepted id must be addressable, including flag-shaped ids.
        for card_id in ('--format', '--manifest', '--force', '--', '-plain'):
            save(dict(card, id=card_id, caption='Selected literal id'))
            assert run(project, 'validate').returncode == 0
            shown = run(project, 'show', '--manifest', 'howl.json', '--', card_id)
            assert shown.returncode == 0, (card_id, shown.stdout, shown.stderr)
            assert f'id:       {card_id}\n' in shown.stdout
            caption = run(project, 'caption', '--platform', 'x', '--', card_id)
            assert caption.returncode == 0 and caption.stdout == 'Selected literal id\n'
        reject('show', '--')
        reject('show', '--unknown')
        reject('show', '--manifest', '--')
        print('hardening: containment, regular files, collisions, write failures, Markdown, launcher: OK')


if __name__ == '__main__':
    verify()
