"""Adapta o modelo oficial da OAT 4 sem criar resultados ou evidências."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import re
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "apresentacao" / "Modelo de Apresentação.pptx"
OUTPUT = ROOT / "apresentacao" / "OAT4_MecaniQA.pptx"
NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
}
for prefix, uri in NS.items():
    if prefix not in ("rel", "ct"):
        ET.register_namespace(prefix, uri)


def q(prefix: str, name: str) -> str:
    return f"{{{NS[prefix]}}}{name}"


def set_shape_text(shape: ET.Element, lines: list[str]) -> None:
    tx_body = shape.find("p:txBody", NS)
    paragraphs = tx_body.findall("a:p", NS) if tx_body is not None else shape.findall(".//a:p", NS)
    while len(paragraphs) < len(lines) and paragraphs:
        clone = deepcopy(paragraphs[-1])
        tx_body.append(clone)
        paragraphs.append(clone)
    for index, paragraph in enumerate(paragraphs):
        text_nodes = paragraph.findall(".//a:t", NS)
        value = lines[index] if index < len(lines) else ""
        if text_nodes:
            text_nodes[0].text = value
            for node in text_nodes[1:]:
                node.text = ""
        elif value:
            run = ET.SubElement(paragraph, q("a", "r"))
            ET.SubElement(run, q("a", "rPr"), {"lang": "pt-BR"})
            ET.SubElement(run, q("a", "t")).text = value


def shapes(root: ET.Element) -> list[ET.Element]:
    return root.findall(".//p:sp", NS)


def shape_by_name(root: ET.Element, ending: str) -> ET.Element:
    for shape in shapes(root):
        props = shape.find("p:nvSpPr/p:cNvPr", NS)
        if props is not None and props.get("name", "").endswith(ending):
            return shape
    raise KeyError(f"Shape não encontrado: {ending}")


def body_shape(root: ET.Element) -> ET.Element:
    for shape in shapes(root):
        ph = shape.find("p:nvSpPr/p:nvPr/p:ph", NS)
        if ph is not None and ph.get("type") == "body":
            return shape
    return shape_by_name(root, "p16")


def replace_title_footer(root: ET.Element, title: str) -> None:
    for shape in shapes(root):
        texts = [node.text or "" for node in shape.findall(".//a:t", NS)]
        if texts and "Título da Apresentação" in " ".join(texts):
            set_shape_text(shape, ["MecâniQA Automotive Tech • OAT 4"])


CONTENT = [
    ("Contextualização do problema", [
        "Picos de tráfego variam ao longo do dia.",
        "Respostas 4xx e 5xx afetam a disponibilidade percebida.",
        "Sem observabilidade, mudanças e falhas são difíceis de localizar.",
        "Histórico horário pode apoiar previsão de volume e erros.",
    ]),
    ("Objetivo da solução", [
        "Monitorar requisições da API Django com Prometheus e Grafana.",
        "Construir uma série temporal de sucesso e erro.",
        "Comparar sete baselines com um modelo tradicional.",
        "Avaliar previsões temporalmente e documentar evidências reais.",
    ]),
    ("Arquitetura da solução", [
        "API Django: endpoint de manutenção e métricas Prometheus.",
        "Prometheus: scraping a cada 5 s; target mecaniqa-django-api.",
        "Grafana: datasource Prometheus e dois dashboards provisionados.",
        "Pipeline: coleta → preparação → features → modelos → métricas.",
    ]),
    ("Ambiente funcionando — PENDENTE", [
        "Endpoints: /health/, /api/manutencoes/ e /metrics.",
        "URLs locais: API :8000 · Prometheus :9090 · Grafana :3000.",
        "Target Prometheus em UP: PENDENTE — sem captura em artifacts/evidence/.",
        "Health e métricas em execução: PENDENTE — validar e capturar evidência.",
    ]),
    ("Dashboard: requisições com sucesso", [
        "JSON real disponível: artifacts/grafana/sucessos.json.",
        "Total/h: sum(increase(mecaniqa_api_requests_success_total[1h])).",
        "Taxa/min: sum(rate(mecaniqa_api_requests_success_total[5m])) * 60.",
        "Painel com dados e captura de tela: PENDENTE em artifacts/evidence/.",
    ]),
    ("Dashboard: requisições com erro", [
        "JSON real disponível: artifacts/grafana/erros.json.",
        "Total/h: sum(increase(mecaniqa_api_requests_error_total[1h])).",
        "Taxa/min separada por error_class (4xx/5xx).",
        "Painel com dados e captura de tela: PENDENTE em artifacts/evidence/.",
    ]),
    ("Estratégia de coleta", [
        "Janela pretendida: últimas 72 horas; passo padrão: 1 hora.",
        "Fonte: API HTTP query_range do Prometheus.",
        "Campos de saída: timestamp, sucesso e erro.",
        "Arquivo data/raw/serie_temporal_3dias.csv: PENDENTE — não encontrado.",
    ]),
    ("Série temporal coletada — PENDENTE", [
        "Sucesso por hora: PENDENTE — CSV e figura não encontrados.",
        "Erro por hora: PENDENTE — CSV e figura não encontrados.",
        "Quantidade de observações: PENDENTE — sem série bruta disponível.",
        "Não há valores ou gráficos observados para apresentar.",
    ]),
    ("Sete modelos baseline", [
        "Lags: lag_1h · lag_3h · lag_12h · lag_24h.",
        "Médias móveis: 3 h · 12 h · 24 h, deslocadas para evitar vazamento.",
        "Cada baseline usa somente observações anteriores ao instante previsto.",
        "Desempenho numérico: PENDENTE — métricas não encontradas.",
    ]),
    ("Avaliação progressiva — PENDENTE", [
        "Partições cumulativas: p1_18h · p2_36h · p3_54h · p4_72h.",
        "Métricas previstas: MAE e MSE por modelo, alvo e partição.",
        "Arquivo data/results/metricas_modelos.csv: PENDENTE — não encontrado.",
        "Valores de MAE/MSE e gráficos comparativos não disponíveis.",
    ]),
    ("Feature Engineering", [
        "Calendário: hora, dia da semana, fim de semana e período do dia.",
        "Memória: lags 1/3/12/24 h; médias e desvios móveis deslocados.",
        "Tendência: diferença em relação à observação anterior.",
        "Ciclo diário: seno e cosseno da hora; cálculo causal no código.",
    ]),
    ("Modelo tradicional e comparação — PENDENTE", [
        "Random Forest separado para sucesso e erro está implementado.",
        "Divisão temporal 80/20 e imputação mediana no pipeline.",
        "Comparação contra baselines: PENDENTE — sem metricas_modelos.csv.",
        "Melhor modelo por alvo: PENDENTE — resultados não encontrados.",
    ]),
]


def customize_content_slide(xml_bytes: bytes, title: str, bullets: list[str]) -> bytes:
    root = ET.fromstring(xml_bytes)
    for shape in shapes(root):
        current = " ".join(n.text or "" for n in shape.findall(".//a:t", NS))
        if "Título da Página" in current:
            set_shape_text(shape, [title])
        if "Título da Apresentação" in current:
            set_shape_text(shape, ["MecâniQA Automotive Tech • OAT 4"])
    set_shape_text(body_shape(root), bullets)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def customize_cover(xml_bytes: bytes) -> bytes:
    root = ET.fromstring(xml_bytes)
    candidates = shapes(root)
    set_shape_text(candidates[0], ["MecâniQA Automotive Tech", "Sistemas de Informação"])
    set_shape_text(candidates[1], ["Integrantes:", "PENDENTE — nomes não encontrados nos arquivos disponíveis"])
    set_shape_text(candidates[2], ["OAT 4 — Observabilidade em Nuvem e Predição de Requisições"])
    set_shape_text(candidates[3], ["2026"])
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def customize_agenda(xml_bytes: bytes) -> bytes:
    root = ET.fromstring(xml_bytes)
    items = {
        "Resumo item 1": "1. Observabilidade — API, Prometheus e Grafana",
        "Resumo item 2": "2. Dados — coleta, cobertura e qualidade",
        "Resumo item 3": "3. Modelagem — baselines, features e Random Forest",
        "Resumo item 4": "4. Avaliação — MAE, MSE e limitações",
        "Resumo item 5": "5. Evidências — resultados disponíveis e pendências",
    }
    for shape in shapes(root):
        txt = " ".join(n.text or "" for n in shape.findall(".//a:t", NS))
        if txt.strip() == "Agenda": set_shape_text(shape, ["Agenda"])
        elif "O objetivo dessa apresentação" in txt:
            set_shape_text(shape, ["Objetivo: apresentar solução, evidências disponíveis e pendências sem estimar resultados."])
        else:
            for key, value in items.items():
                if key in txt:
                    set_shape_text(shape, [value])
                    break
        if "Título da Apresentação" in txt: set_shape_text(shape, ["MecâniQA Automotive Tech • OAT 4"])
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def customize_final(xml_bytes: bytes) -> bytes:
    root = ET.fromstring(xml_bytes)
    for shape in shapes(root):
        txt = " ".join(n.text or "" for n in shape.findall(".//a:t", NS))
        if txt.strip() == "Referências": set_shape_text(shape, ["Conclusão e referências"])
        elif txt.strip() == "Referências do projeto":
            set_shape_text(shape, [
                "Resultados medidos e melhor modelo: PENDENTE — dados e métricas ausentes.",
                "Limitações: falta coleta real de 72 h e capturas do ambiente/dashboards.",
                "Próximos passos: gerar tráfego, coletar, executar pipeline e revisar métricas.",
                "Fontes do projeto: README.md; docker-compose.yml; prometheus/prometheus.yml.",
                "Implementação: analysis/collect_prometheus.py, train_models.py e evaluate.py.",
            ])
        elif "Título da Apresentação" in txt: set_shape_text(shape, ["MecâniQA Automotive Tech • OAT 4"])
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def build() -> Path:
    if not TEMPLATE.exists():
        raise FileNotFoundError(f"Modelo oficial não encontrado: {TEMPLATE}")
    with zipfile.ZipFile(TEMPLATE, "r") as src:
        parts = {name: src.read(name) for name in src.namelist()}
    slide_names = [f"ppt/slides/slide{i}.xml" for i in range(1, 9)]
    for n in slide_names:
        if n not in parts: raise ValueError(f"Slide ausente no modelo: {n}")
    parts[slide_names[0]] = customize_cover(parts[slide_names[0]])
    parts[slide_names[1]] = customize_agenda(parts[slide_names[1]])
    original_content = parts["ppt/slides/slide4.xml"]
    original_final = parts["ppt/slides/slide8.xml"]
    for number, (title, bullets) in enumerate(CONTENT, start=3):
        slide_file = f"ppt/slides/slide{number}.xml"
        parts[slide_file] = customize_content_slide(original_content, title, bullets)
        if number != 4:
            rel_name = f"ppt/slides/_rels/slide{number}.xml.rels"
            parts[rel_name] = parts["ppt/slides/_rels/slide4.xml.rels"]
    parts["ppt/slides/slide15.xml"] = customize_final(original_final)
    parts["ppt/slides/_rels/slide15.xml.rels"] = parts["ppt/slides/_rels/slide8.xml.rels"]

    pres = ET.fromstring(parts["ppt/presentation.xml"])
    rels = ET.fromstring(parts["ppt/_rels/presentation.xml.rels"])
    slide_list = pres.find("p:sldIdLst", NS)
    existing_rids = {r.get("Id") for r in rels.findall("rel:Relationship", NS)}
    rid_nums = [int(x[3:]) for x in existing_rids if re.fullmatch(r"rId\d+", x)]
    next_rid = max(rid_nums, default=0) + 1
    slide_ids = [int(el.get("id")) for el in list(slide_list)]
    next_slide_id = max(slide_ids, default=255) + 1
    for number in range(9, 16):
        rid = f"rId{next_rid}"; next_rid += 1
        ET.SubElement(rels, q("rel", "Relationship"), {
            "Id": rid,
            "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide",
            "Target": f"slides/slide{number}.xml",
        })
        ET.SubElement(slide_list, q("p", "sldId"), {"id": str(next_slide_id), q("r", "id"): rid})
        next_slide_id += 1
    parts["ppt/presentation.xml"] = ET.tostring(pres, encoding="utf-8", xml_declaration=True)
    parts["ppt/_rels/presentation.xml.rels"] = ET.tostring(rels, encoding="utf-8", xml_declaration=True)
    types = ET.fromstring(parts["[Content_Types].xml"])
    for number in range(9, 16):
        ET.SubElement(types, q("ct", "Override"), {
            "PartName": f"/ppt/slides/slide{number}.xml",
            "ContentType": "application/vnd.openxmlformats-officedocument.presentationml.slide+xml",
        })
    parts["[Content_Types].xml"] = ET.tostring(types, encoding="utf-8", xml_declaration=True)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED) as dst:
        for name, data in parts.items(): dst.writestr(name, data)
    return OUTPUT


if __name__ == "__main__":
    print(build())
