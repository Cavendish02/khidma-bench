"""paper/refs/arxiv_snapshot.xml (arXiv API response) -> paper/refs.bib. Only references fetched from arXiv are cited;
the non-arXiv ones in EXTRA were each checked by hand at the URL given."""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NS = {"a": "http://www.w3.org/2005/Atom"}
KEYS = {"2406.12045": "yao2024taubench", "2506.07982": "barres2025tau2", "2307.16789": "qin2023toolllm",
        "2601.05101": "kubrak2026arabicprompts", "2509.20957": "ersoy2025toolcalling", "2603.16901": "nacar2026language",
        "2609.23490": "kuang2026babelarena", "2505.15935": "hofman2025maps", "2611.07203": "uhlig2026taulilt",
        "2606.28715": "nguyen2026seataubench", "2610.19638": "yano2026jtau", "2604.24929": "kim2026gaialilt"}
EXTRA = """@misc{arabicagenteval,
  title = {arabic-agent-eval: Arabic function-calling benchmark with dialect splits},
  author = {{Moshe-ship}}, year = {2026}, howpublished = {\\url{https://github.com/Moshe-ship/arabic-agent-eval}}
}
@misc{aurora,
  title = {{AURORA} Multilingual {LLM} Benchmark}, author = {{LILT}}, year = {2026},
  howpublished = {\\url{https://aurora.lilt.com/}}
}
"""


def main():
    out = []
    for e in ET.parse(ROOT / "paper" / "refs" / "arxiv_snapshot.xml").getroot().findall("a:entry", NS):
        aid = re.sub(r"v\d+$", "", e.find("a:id", NS).text.split("/abs/")[-1])
        title = " ".join(e.find("a:title", NS).text.split()).replace("$τ$", "$\\tau$").replace("$τ^2$", "$\\tau^2$").replace("τ", "$\\tau$")
        authors = " and ".join(a.find("a:name", NS).text for a in e.findall("a:author", NS))
        out.append(f"@article{{{KEYS[aid]},\n  title = {{{title}}},\n  author = {{{authors}}},\n"
                   f"  journal = {{arXiv preprint arXiv:{aid}}},\n  year = {{{e.find('a:published', NS).text[:4]}}}\n}}\n")
    (ROOT / "paper" / "refs.bib").write_text("".join(sorted(out)) + EXTRA, encoding="utf-8")
    print(len(out), "arXiv entries +", EXTRA.count("@misc"), "misc")


if __name__ == "__main__":
    main()
