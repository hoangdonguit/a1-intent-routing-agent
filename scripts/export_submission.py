"""Export auditable Markdown to 8-page report and slides; optional matplotlib."""
import hashlib
import json
from pathlib import Path
import re
import textwrap

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'docs/submission'


def export(source, target, slides=False):
    text = source.read_text()
    parts = re.split(r'^## ', text, flags=re.MULTILINE)
    if slides:
        sections = [parts[0].lstrip('# '), *parts[1:]]
    else:
        sections = parts[1:]
        assert len(sections) == 8
    with PdfPages(target, metadata={'Title': 'A1 - NT539.R11 - Group12',
                                   'Author': 'Group12', 'Subject': 'Evidence draft; acceptance incomplete'}) as pdf:
        for number, section in enumerate(sections, 1):
            title, _, body = section.partition('\n')
            fig = plt.figure(figsize=(13.33, 7.5) if slides else (8.27, 11.69))
            fig.patch.set_facecolor('white')
            fig.text(.08, .94, textwrap.fill(title, 62 if slides else 66),
                     fontsize=23 if slides else 15, va='top', weight='bold', color='#153553')
            paragraphs = body.strip().split('\n\n')
            rendered = []
            for para in paragraphs:
                if slides:
                    for line in para.splitlines():
                        rendered.extend(textwrap.wrap('• '+line, 75, break_long_words=False, break_on_hyphens=False))
                else:
                    rendered.extend(textwrap.wrap(' '.join(para.splitlines()), 95, break_long_words=False, break_on_hyphens=False))
                rendered.append('')
            limit = 21 if slides else 58
            if len(rendered) > limit:
                raise ValueError(f'Page overflow in {source.name}, page {number}: {len(rendered)} lines')
            fig.text(.08, .80 if slides else .86, '\n'.join(rendered),
                     fontsize=18 if slides else 10.3, linespacing=1.55 if slides else 1.48, va='top')
            fig.text(.08, .035, f'NT539.R11 · Nhóm12 · Bản thảo / nghiệm thu chưa đủ · {number}/{len(sections)}',
                     fontsize=10 if slides else 8, color='#666666')
            pdf.savefig(fig)
            plt.close(fig)
    return len(sections)


def main():
    plt.rcParams['font.family'] = 'DejaVu Sans'
    counts = {}
    for stem, slides in [('report', False), ('slides', True)]:
        counts[stem] = export(DEST/(stem+'.md'), DEST/(stem+'.pdf'), slides)
    paths = [DEST/name for name in ('report.md', 'report.pdf', 'slides.md', 'slides.pdf')]
    manifest = {'scope': 'submission draft; not ready to submit', 'pages': counts,
                'renderer': 'matplotlib '+matplotlib.__version__, 'font': 'DejaVu Sans',
                'sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    (DEST/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(json.dumps(counts))


if __name__ == '__main__':
    main()
