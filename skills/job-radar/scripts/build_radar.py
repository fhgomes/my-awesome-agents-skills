#!/usr/bin/env python3
"""Merge, dedupe, read-fit fusion, hard rules and explainable scoring for one candidate workspace.

Usage:
  python build_radar.py rubric <ws>                      write <ws>/rubric.md (what analysts read) from the profile
  python build_radar.py build  <ws> [--today YYYY-MM-DD] [--top N]
                                                         write <ws>/out/jobs-final.json, out/radar.html, out/shortlist.md
  python build_radar.py stats  <ws> [--today YYYY-MM-DD] print counts, write nothing

Reads (all relative to <ws>; anything missing is skipped):
  profile.yaml (or profile.json)      every preference: families and weights, floors, FX, metro area, work model,
                                      consultancies, gig platforms, hold/in-process, languages, years rules, not-gaps...
  data/jobs/*.json                    collector outputs  {"source":..,"coverage":..,"jobs":[..]}
  data/jd/<id>.md                     posting text, only read for keyword classification of postings not yet read
  data/fit/*.json                     analyst verdicts (list of fit objects); open=false removes the job
  data/companies/*.json               dossiers {"companies":[..]}
  overrides.json                      the candidate's decisions: drop, patch, status, notes, reasons, fit (always win)
Never reads private/ (contact, current package, diversity data stay out of every output).

Nothing about any candidate is hardcoded here: every preference comes from the profile, with the documented
defaults in DEFAULT_SCORING below. `profile.scoring` overrides any key of DEFAULT_SCORING.
"""
import argparse
import html as H
import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from common import (company_files, company_key, die, fit_files, jobs_files, load_profile, norm, norm_url,  # noqa: E402
                    now_iso, parse_date, pget, read_json, title_key, today_date, utf8_stdout, write_json,
                    write_text, ws_arg)

TEMPLATE = os.path.join(SKILL, "assets", "radar-template.html")

# ------------------------------------------------------------------ defaults (documented; profile overrides)
DEFAULT_SCORING = {             # keys and defaults = references/scoring.md section 1 (profile.scoring overrides)
    "role_unmatched": 6,          # title passed include_regex but matched no family
    "stack": {"central": 15, "accepted": 10, "no": 0,                 # read (fit `stack`)
              "core": 15, "similar": 10, "adjacent": 8, "none": 0},    # unread keyword guess
    "stack_by_family": {},        # {family_id: {stack value: points}}
    "ai": {"accepted": 12, "keyword_core": 12, "keyword_some": 7},
    "company": {"dossier": 7, "prefer": 5},   # global bonus: companies.global_bonus
    "domain": {"deep": 6, "other": 3},
    "recency": [{"days": 14, "points": 4}, {"days": 30, "points": 2}],
    "eligibility": {"yes": 0, "likely": -4, "unclear": -10, "no": -40},
    "gig": -15,
    "below_floor": -30,
    "lang_block": -60,
    "unread_no_core_stack": -35,
    "fit": {"strong": 10, "strong_with_gaps": 4, "good": 0, "weak": -25, "no": -60, "unread": 0},
    "far": -60,
    "level_low": -40,
    # parsing knobs (not points): documented here, overridable the same way
    "domain_min_hits": 3,          # unread: keyword hits for a domain match
    "stack_core_mentions": 4,      # unread: core term this many times = core
    "stack_core_mentions_with_framework": 2,   # ... or this many plus a framework of that ecosystem
    "hours_per_month": 160,
    "yearly_if_monthly_usd_above": 30000,      # salary text without a period above this (USD) is yearly
}
FRAMEWORKS = {"java": r"spring|\bjvm\b|quarkus|micronaut|hibernate", "python": r"django|flask|fastapi|pydantic|celery",
              "go": r"\bgin\b|grpc|goroutine", "typescript": r"node\.?js|nestjs|express|react|angular",
              "javascript": r"node\.?js|express|react|vue", "kotlin": r"ktor|spring|coroutines",
              "ruby": r"rails|sinatra", ".net": r"asp\.net|entity framework", "c#": r"asp\.net|\.net",
              "php": r"laravel|symfony", "scala": r"akka|spark|play framework", "elixir": r"phoenix|\botp\b",
              "rust": r"tokio|actix"}
WORK_MODEL_POINTS = {"remote": 18, "hybrid": 10, "unknown": 9, "onsite": 3}   # profile.work_model.points
GLOBAL_BONUS = 8                                                                # profile.companies.global_bonus
CONSULTANCY_PENALTY = (-8, -60)    # profile.companies.consultancies.{strong_penalty, other_penalty}
HARD_FLAGS = ("below", "far", "lang_block", "level_low", "gig")   # + eligible no + consultancy 2 (scoring.md §4)
VERDICTS = ["strong", "good", "weak", "no", "unread"]
VERDICT_RANK = {"strong": 4, "good": 3, "weak": 2, "no": 1, "unread": 0}
LEGACY_VERDICT = {"forte": "strong", "bom": "good", "fraco": "weak", "nao": "no", "não": "no", "nao_lido": "unread"}
STATUSES = ["saved", "applied", "interviewing", "offer", "rejected", "discarded"]
ACTIVE = {"saved", "applied", "interviewing", "offer"}
LEVEL_RANK = {"intern": 0, "junior": 0, "mid": 1, "senior": 2, "staff": 3, "staff+": 3, "principal": 4,
              "distinguished": 5}

# Generic knowledge (not preferences): what a category, a language or a country looks like in text.
OFF_SCOPE_RX = {
    "data_engineering": r"data engineer|engenh\w* de dados|data architect|arquitet\w* de dados|\betl\b|analytics engineer",
    "data_science": r"data scien|cientista de dados|data analyst|analista de dados",
    "ml_research": r"research scientist|ml research|machine learning research|applied scientist|"
                   r"machine learning engineer|\bml engineer|\bmle\b",
    "presales_quota": r"pre-?sales|sales engineer|technical sales|account executive|account manager|sales specialist",
    "ai_training_gig": r"ai trainer|ai training|data annotat|annotator|\brater\b|ai tutor",
    "devops_sre": r"devops|site reliability|\bsre\b|infrastructure engineer",
    "security": r"security|seguran[cç]a|appsec|pentest",
    "qa": r"\bqa\b|quality assurance|\btest(ing|er)?\b|\bsdet\b",
    "frontend": r"front.?end",
    "mobile": r"mobile|android|\bios\b|flutter|react native",
    "product_management": r"product manager|product owner|program manager|project manager",
    "design": r"designer|\bux\b",
    "recruiting": r"recruit|talent acquisition|sourcer",
    "management": r"engineering manager|\bhead of\b|director|\bvp\b|gerente",
    "intern_junior": r"\bintern\b|estagi|j[uú]nior|\bjr\b|trainee",
}
# slugs used in references/profile-schema.md
OFF_SCOPE_RX["frontend_only"] = OFF_SCOPE_RX["frontend"]
OFF_SCOPE_RX["sre_only"] = OFF_SCOPE_RX["devops_sre"]
OFF_SCOPE_RX["people_management"] = OFF_SCOPE_RX["management"]
GENERIC_TITLE_WORDS = {"software", "engineer", "engineering", "engenheiro", "engenheira", "engenharia", "developer",
                       "desenvolvedor", "desenvolvedora", "dev", "senior", "sr", "backend", "back", "end", "fullstack",
                       "full", "stack", "de", "of", "and", "e", "the", "ii", "iii", "iv"}
TERM_RX = {
    "java": r"(?<![\w.#+])java(?!script)(?![\w#+])",
    "go": r"\bgolang\b|(?<![\w.#+])go(?=[,/)]|\s*(?:lang|developer|engineer|backend|services|microservices)\b)",
    "c": r"(?<![\w.#+])c(?=[,/])",
    "r": r"(?<![\w.#+])r(?=[,/])",
    ".net": r"(?<![\w])\.net(?![\w])|\bdotnet\b|c#",
    "node": r"node\.?js|(?<![\w.#+])node(?![\w#+])",
}
AI_RX = re.compile(r"\bllms?\b|gen ?ai|generative ai|\bgenai\b|ai agents?|agentic|\brag\b|ia generativa|"
                   r"intelig[eê]ncia artificial|copilot|\bmcp\b|prompt|machine learning|\bml\b|ai[- ]first|"
                   r"ai[- ]native|foundation models?", re.I)
AI_TITLE_RX = re.compile(r"\bai\b|\bia\b|gen ?ai|\bagents?\b|\bllm|machine learning", re.I)
LANG_NAMES = {"es": r"spanish|espanhol|espa[nñ]ol|castellano", "en": r"english|ingl[eêé]s", "pt": r"portuguese|portugu[eê]s",
              "fr": r"french|franc[eê]s|fran[cç]ais", "de": r"german|alem[aã]o|deutsch", "it": r"italian|italiano",
              "nl": r"dutch|holand[eê]s", "pl": r"polish", "ja": r"japanese|japon[eê]s", "zh": r"mandarin|chinese",
              "ko": r"korean"}
LANG_REQ = re.compile(r"fluent|fluency|native|advanced|required|requir|must|mandatory|proficien|bilingual|exige|exig|"
                      r"obrigat|fluente|nativo|avan[cç]ado|necess|imprescind|indispens", re.I)
LANG_SOFT = re.compile(r"plus|nice to have|bonus|preferred|desej|diferencial|not required|optional|opcional|"
                       r"a plus|is a plus|language models?", re.I)
STOPWORDS = {"en": [" the ", " and ", " with ", " you ", " our "], "pt": [" você ", " para ", " com ", " não ", " nossa "],
             "es": [" el ", " los ", " las ", " una ", " con ", " nuestro ", " y "]}
COUNTRY_NAMES = {"BR": ["brazil", "brasil"], "US": ["united states", "usa", "u.s.", "us only"], "CA": ["canada"],
                 "MX": ["mexico"], "AR": ["argentina"], "CO": ["colombia"], "CL": ["chile"], "PE": ["peru"],
                 "UY": ["uruguay", "uruguai"], "PT": ["portugal"], "ES": ["spain", "espana", "espanha"],
                 "GB": ["united kingdom", "uk", "england"], "IE": ["ireland"], "DE": ["germany", "deutschland", "alemanha"],
                 "FR": ["france", "franca"], "NL": ["netherlands"], "PL": ["poland"], "IN": ["india"],
                 "AU": ["australia"], "IL": ["israel"]}
COUNTRY_LANG = {"BR": "pt", "PT": "pt", "US": "en", "GB": "en", "CA": "en", "AU": "en", "IE": "en", "ES": "es",
                "MX": "es", "AR": "es", "CO": "es", "CL": "es", "PE": "es", "UY": "es", "DE": "de", "FR": "fr"}
REGION_RX = {"latam": r"latam|latin america|america latina|south america|america do sul",
             "americas": r"\bamericas\b", "global": r"\bglobal\b|worldwide|anywhere|world ?wide|qualquer lugar",
             "emea": r"\bemea\b", "europe": r"europe|\beu\b|european union|europa", "apac": r"\bapac\b|\basia\b"}
LOC_GENERIC = {"remote", "remoto", "remota", "hybrid", "hibrido", "hibrida", "onsite", "on", "site", "presencial",
               "home", "office", "anywhere", "worldwide", "global", "latam", "latin", "america", "americas", "emea",
               "europe", "apac", "south", "state", "metropolitan", "area", "region", "greater", "and", "e", "or",
               "ou", "de", "do", "da", "only", "country", "multiple", "locations", "first"}
SENIORISH_RX = re.compile(r"\bsenior\b|\bs[eê]nior\b|\bsr\b|\bpleno\b|\bmid\b|\bj[uú]nior\b|\bjr\b|\bii\b|\biii\b", re.I)
STAFFISH_RX = re.compile(r"staff|principal|distinguished|fellow|architect|arquitet|\blead\b|l[ií]der|head|especialista|"
                         r"specialist", re.I)

# ------------------------------------------------------------------ i18n for generated text
T = {
    "en": {
        "in_process": "In process: {stage}", "hold": "On hold: {reason}", "you_have": "(you have {n})",
        "years": "year(s)", "title": "Job radar", "shortlist": "Shortlist", "generated": "Generated",
        "ref_date": "reference date", "rules_line": "Jobs that match and pass every rule, eligible, not discarded, "
        "rejected, on hold or already in progress; top {n} by score, grouped by company.",
        "connects": "Connects", "gaps": "Gaps", "posting": "posting", "apply": "apply", "progress": "Already in progress",
        "on_hold": "On hold (shown, never pushed)", "none": "No job passes the rules yet.",
        "verdict": {"strong": "strong match", "good": "match", "weak": "weak match", "no": "no match",
                    "unread": "posting not opened", "": "not read yet"},
        "wm": {"remote": "remote", "hybrid": "hybrid", "onsite": "on-site", "unknown": "work model unknown"},
        "status": {"saved": "saved", "applied": "applied", "interviewing": "interviewing", "offer": "offer",
                   "rejected": "rejected", "discarded": "discarded"},
        "m_sources": "Where the postings came from", "m_src_cols": ["Source", "File", "Collected", "Jobs"],
        "m_checked": "Sources checked", "m_chk_cols": ["Source", "Verdict", "Note"], "m_not_covered": "Not covered",
        "m_companies_checked": "Company career pages checked: {n} ({m} with a matching job)",
        "m_pipeline": "From collection to the radar",
        "m_pipe": [("collected", "postings collected"), ("invalid", "without title, company or URL"),
                   ("closed", "marked closed by the source"), ("duplicates", "merged as duplicates"),
                   ("dropped", "dropped by you (overrides)"), ("excluded_title", "outside your target titles"),
                   ("avoided", "companies on your avoid list"),
                   ("not_open", "closed when the analyst opened them"), ("final", "in the radar"),
                   ("eligible", "accept where you live"), ("read", "read against the CV"),
                   ("unread", "not read yet or posting did not open"), ("ok", "match and pass every rule")],
        "m_rubric": "How each posting was read",
        "m_rubric_p": "An analyst read the whole posting against the CV and the rubric (rubric.md) and gave a verdict. "
                      "Connects and gaps come only from what the posting says. Your own verdicts (overrides) win.",
        "m_verdicts": {"strong": "two or more connections and no mandatory requirement missing",
                       "good": "one strong connection; gaps you can work around",
                       "weak": "tangential, or one mandatory requirement missing",
                       "no": "no connection, or the center of the job is outside what you do",
                       "unread": "the posting did not open (login, challenge, 404)"},
        "m_connections": "Connections that count",
        "m_scoring": "How the score is computed (0-100)", "m_sc_cols": ["Component", "Rule", "Points"],
        "m_hard": "Hard rules: a job that breaks one is never marked as a match",
        "m_hard_list": ["does not accept where you live", "posted range tops below your floor",
                        "hybrid or on-site outside your metro area (unless a work-model exception matches)",
                        "requires a language you marked as none",
                        "level below your target (except families in level_exceptions)",
                        "gig or talent-pool platform", "consultancy without a strong brand",
                        "Removed before scoring: closed when opened, titles outside your target, companies on your "
                        "avoid list, ids you dropped"],
        "m_company_cov": "Company research coverage", "m_websearch": "Web searches used: {n}",
        "m_browser_queue": "Waiting for your logged-in browser", "m_shallow": "Shallow dossiers (to redo)",
        "m_limits": "What the data does not guarantee",
        "m_lim": [("unknown_wm", "jobs with unknown work model"), ("no_salary", "jobs without a posted salary"),
                  ("unread", "jobs not read against the CV"), ("beyond", "verdicts where the analyst applied something "
                  "stricter than the rubric (see the job)"), ("unclear", "jobs whose eligibility is unclear")],
        "m_lim_p": "Scores are relative: they rank, they do not promise an interview. Facts about a company come from "
                   "pages read on the collection date; check before quoting them.",
    },
    "pt-BR": {
        "in_process": "Em processo: {stage}", "hold": "Em espera: {reason}", "you_have": "(você tem {n})",
        "years": "ano(s)", "title": "Radar de vagas", "shortlist": "Lista curta", "generated": "Gerado em",
        "ref_date": "data de referência", "rules_line": "Vagas que casam e passam em todas as regras, aceitam onde "
        "você mora, sem descartadas, recusadas, em espera ou já em andamento; as {n} de maior nota, agrupadas por empresa.",
        "connects": "Conecta", "gaps": "Falta", "posting": "anúncio", "apply": "candidatura", "progress": "Já em andamento",
        "on_hold": "Em espera (aparecem, nunca são empurradas)", "none": "Nenhuma vaga passa nas regras ainda.",
        "verdict": {"strong": "casa forte", "good": "casa", "weak": "casa pouco", "no": "não casa",
                    "unread": "anúncio não abriu", "": "ainda não lida"},
        "wm": {"remote": "remoto", "hybrid": "híbrido", "onsite": "presencial", "unknown": "modelo não informado"},
        "status": {"saved": "salva", "applied": "aplicada", "interviewing": "em entrevistas", "offer": "oferta",
                   "rejected": "recusada", "discarded": "descartada"},
        "m_sources": "De onde vieram os anúncios", "m_src_cols": ["Fonte", "Arquivo", "Coleta", "Vagas"],
        "m_checked": "Fontes verificadas", "m_chk_cols": ["Fonte", "Veredito", "Nota"], "m_not_covered": "Não coberto",
        "m_companies_checked": "Páginas de carreira verificadas: {n} ({m} com vaga que casa no título)",
        "m_pipeline": "Da coleta ao radar",
        "m_pipe": [("collected", "anúncios coletados"), ("invalid", "sem título, empresa ou URL"),
                   ("closed", "marcados como fechados pela fonte"), ("duplicates", "unidos como duplicados"),
                   ("dropped", "tirados por você (overrides)"), ("excluded_title", "fora dos títulos-alvo"),
                   ("avoided", "empresas na sua lista de evitar"),
                   ("not_open", "fechados quando o analista abriu"), ("final", "no radar"),
                   ("eligible", "aceitam onde você mora"), ("read", "lidos contra o CV"),
                   ("unread", "ainda não lidos ou anúncio não abriu"), ("ok", "casam e passam em todas as regras")],
        "m_rubric": "Como cada anúncio foi lido",
        "m_rubric_p": "Um analista leu o anúncio inteiro contra o CV e a régua (rubric.md) e deu um veredito. "
                      "Conecta e Falta vêm só do que o anúncio diz. Os seus vereditos (overrides) vencem.",
        "m_verdicts": {"strong": "duas ou mais conexões e nenhum obrigatório faltando",
                       "good": "uma conexão forte; lacunas contornáveis",
                       "weak": "tangencial, ou falta um obrigatório",
                       "no": "sem conexão, ou o centro da vaga está fora do que você faz",
                       "unread": "o anúncio não abriu (login, desafio, 404)"},
        "m_connections": "Conexões que contam",
        "m_scoring": "Como a nota é calculada (0-100)", "m_sc_cols": ["Componente", "Regra", "Pontos"],
        "m_hard": "Regras duras: vaga que quebra uma nunca aparece como \"casa\"",
        "m_hard_list": ["não aceita onde você mora", "faixa anunciada com topo abaixo do seu piso",
                        "híbrida ou presencial fora da sua região metropolitana (salvo exceção de modelo)",
                        "exige idioma que você marcou como none",
                        "nível abaixo do alvo (exceto famílias em level_exceptions)",
                        "plataforma de gig ou banco de talentos", "consultoria sem marca forte",
                        "Saem antes da nota: fechadas ao abrir, títulos fora do alvo, empresas na lista de evitar, "
                        "ids que você tirou"],
        "m_company_cov": "Cobertura da pesquisa de empresas", "m_websearch": "Buscas na web usadas: {n}",
        "m_browser_queue": "Esperando o seu navegador logado", "m_shallow": "Dossiês rasos (refazer)",
        "m_limits": "O que os dados não garantem",
        "m_lim": [("unknown_wm", "vagas sem modelo de trabalho informado"), ("no_salary", "vagas sem salário anunciado"),
                  ("unread", "vagas não lidas contra o CV"), ("beyond", "vereditos em que o analista aplicou algo mais "
                  "duro que a régua (ver a vaga)"), ("unclear", "vagas com elegibilidade a confirmar")],
        "m_lim_p": "A nota é relativa: ordena, não promete entrevista. Fatos sobre empresas vêm de páginas lidas na data "
                   "da coleta; confira antes de citar.",
    },
}
SCORE_ROWS = {
    "en": [("role", "family weight from your profile (no family: role_unmatched)"),
           ("stack", "read: central / accepted / no · unread guess: core / similar / adjacent / none"),
           ("ai", "read: a kind you accept · unread guess: core / some"),
           ("model", "remote / hybrid / unknown / on-site (a work-model exception uses its own points)"),
           ("global", "global company"), ("dossier", "company has a dossier"), ("prefer", "on your prefer list"),
           ("domain", "your domains (deep / other levels)"), ("recent", "posted recently (from the build date)"),
           ("eligible", "yes / likely / unclear / no"), ("gig", "gig or talent-pool platform"),
           ("consultancy", "strong brand / other"), ("below", "posted range tops below your floor"),
           ("lang_block", "requires a language you do not speak"),
           ("unread_no_core_stack", "not read yet and no core stack in the text (provisional)"),
           ("fit", "strong / strong with gaps / good / weak / no / unread"),
           ("far", "hybrid or on-site outside your metro"), ("level_low", "level below target")],
    "pt-BR": [("role", "peso da família no seu perfil (sem família: role_unmatched)"),
              ("stack", "lida: central / aceita / não · palpite sem leitura: núcleo / similar / adjacente / nenhuma"),
              ("ai", "lida: tipo que você aceita · palpite sem leitura: núcleo / alguma"),
              ("model", "remoto / híbrido / não informado / presencial (exceção usa os próprios pontos)"),
              ("global", "empresa global"), ("dossier", "empresa tem dossiê"), ("prefer", "na sua lista de preferidas"),
              ("domain", "seus domínios (profundo / outros níveis)"), ("recent", "publicada há pouco (pela data do build)"),
              ("eligible", "sim / provável / a confirmar / não"), ("gig", "plataforma de gig ou banco de talentos"),
              ("consultancy", "marca forte / demais"), ("below", "topo da faixa abaixo do piso"),
              ("lang_block", "exige idioma que você não fala"),
              ("unread_no_core_stack", "ainda não lida e sem a sua stack no texto (provisório)"),
              ("fit", "forte / forte com lacunas / casa / pouco / não / não abriu"),
              ("far", "híbrida ou presencial fora da sua região"), ("level_low", "nível abaixo do alvo")],
}


def tr(ctx, key):
    return T.get(ctx["lang"], T["en"]).get(key, T["en"].get(key))


# ------------------------------------------------------------------ settings from the profile
def deep_merge(base, over):
    out = json.loads(json.dumps(base))
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def term_rx(term):
    """A profile term -> compiled regex. '/regex/' is used as is; known ambiguous names have a safe pattern."""
    t = str(term).strip()
    if len(t) > 2 and t.startswith("/") and t.endswith("/"):
        return re.compile(t[1:-1], re.I)
    low = t.lower()
    if low in TERM_RX:
        return re.compile(TERM_RX[low], re.I)
    return re.compile(r"(?<![\w.#+])" + re.escape(low).replace(r"\ ", r"\s+") + r"(?![\w#+])", re.I)


def skill_terms(name):
    """Ways a posting names a profile skill: the full name, the name without its (parenthetical), and a leading
    acronym with an optional plural ("LLM apps (APIs, RAG, agents)" -> also "LLM apps", "LLMs")."""
    name = str(name).strip()
    out = [name]
    base = re.sub(r"\s*\([^)]*\)", "", name).strip()
    if base and base != name:
        out.append(base)
    first = base.split()[0] if base.split() else ""
    if len(first) >= 2 and first.isupper() and first.isalpha() and first != base:
        out.append("/(?<![A-Za-z0-9_])" + re.escape(first) + "s?(?![A-Za-z0-9_])/")
    return out


def phrase_rx(phrase):
    words = norm(phrase).split()
    return re.compile(r"\b" + r"\s+".join(re.escape(w) for w in words) + r"\b") if words else None


def names_matcher(names):
    """Company list -> function(company_name) -> matched entry or None. Matches by company key, then whole words."""
    items = []
    for n in names or []:
        label = n.get("company") if isinstance(n, dict) else n
        if not label:
            continue
        items.append((company_key(label), re.compile(r"(^|\s)" + re.escape(norm(label)) + r"(\s|$)"), n))

    def match(name):
        k, nn = company_key(name), norm(name)
        for key, rx, entry in items:
            if k == key or rx.search(nn):
                return entry
        return None
    return match


def build_ctx(profile, today):
    lang = pget(profile, "meta.language", "en")
    sc = deep_merge(DEFAULT_SCORING, pget(profile, "scoring", {}) or {})
    # these keep their CONTRACT §3 homes (scoring.md: "Overridden by")
    sc["work_model"] = dict(WORK_MODEL_POINTS, **(pget(profile, "work_model.points", {}) or {}))
    sc["global_bonus"] = pget(profile, "companies.global_bonus", GLOBAL_BONUS)
    sc["consultancy_strong"] = pget(profile, "companies.consultancies.strong_penalty", CONSULTANCY_PENALTY[0])
    sc["consultancy_other"] = pget(profile, "companies.consultancies.other_penalty", CONSULTANCY_PENALTY[1])
    rec = []
    for r in sc.get("recency") or []:
        if isinstance(r, dict) and r.get("days") is not None:
            rec.append((int(r["days"]), int(r.get("points", 0))))
        elif isinstance(r, (list, tuple)) and len(r) == 2:
            rec.append((int(r[0]), int(r[1])))
    sc["recency"] = sorted(rec)

    fams = []
    for f in pget(profile, "target.role_families", []) or []:
        if not isinstance(f, dict) or not f.get("id"):
            continue
        titles = [t for t in (f.get("titles") or []) if t]
        kw = []
        for t in titles:
            words = [w for w in norm(t).split() if w not in GENERIC_TITLE_WORDS]
            if words:
                kw.append(words)
        fams.append({"id": str(f["id"]), "weight": int(f.get("weight", 0) or 0), "titles": titles,
                     "phrases": [(len(norm(t)), phrase_rx(t)) for t in titles if phrase_rx(t)],
                     "match": [re.compile(m, re.I) for m in (f.get("match") or [])], "keywords": kw,
                     "requires_core_stack": bool(f.get("requires_core_stack")),
                     "purpose": f.get("purpose") or "target"})
    inc = pget(profile, "target.title_include_regex", []) or []
    exc = pget(profile, "target.title_exclude_regex", []) or []
    off = pget(profile, "target.off_scope", []) or []
    off_rx = [(o, re.compile(OFF_SCOPE_RX[o], re.I)) for o in off if o in OFF_SCOPE_RX]
    for k, v in (pget(profile, "target.off_scope_regex", {}) or {}).items():
        off_rx.append((k, re.compile(v, re.I)))

    home = str(pget(profile, "location.country", "") or "").upper()
    hire_ok = [str(x) for x in (pget(profile, "eligibility.hire_regions_ok", []) or [])]
    acc_terms, other_terms = [], []
    hire_codes = {h.upper() for h in hire_ok} | ({home} if home else set())
    for code, names in COUNTRY_NAMES.items():
        (acc_terms if code in hire_codes else other_terms).extend(re.escape(n) for n in names)
    hire_low = {h.lower() for h in hire_ok}
    for reg, rx in REGION_RX.items():
        (acc_terms if reg in hire_low else other_terms).append(rx)
    region = pget(profile, "location.region", "")
    spoken, blocked = set(), set()
    langs = pget(profile, "languages", []) or []
    for l in langs:
        if not (isinstance(l, dict) and l.get("lang")):
            continue
        if str(l.get("level", "")).lower() in ("none", "no", "0"):
            blocked.add(str(l["lang"]).lower())   # scoring.md: lang_block only for level `none`
        else:
            spoken.add(str(l["lang"]).lower())
    soft_names = "|".join(LANG_NAMES[c] for c in spoken if c in LANG_NAMES)
    floors = {}
    for f in pget(profile, "compensation.floors", []) or []:
        if isinstance(f, dict) and f.get("currency") and f.get("amount") is not None:
            amt = float(f["amount"])
            per = f.get("period", "month")
            amt = amt / 12 if per == "year" else amt * sc["hours_per_month"] if per == "hour" else amt
            floors[str(f["currency"]).upper()] = amt
    fx = {str(k).upper(): float(v) for k, v in (pget(profile, "compensation.fx_to_usd", {}) or {}).items()}
    fx.setdefault("USD", 1.0)
    skills = {norm(s.get("name")): s for s in (pget(profile, "skills", []) or []) if isinstance(s, dict) and s.get("name")}
    years_rules = []
    for r in pget(profile, "years_rules", []) or []:
        if not isinstance(r, dict) or not r.get("skill"):
            continue
        sk = skills.get(norm(r["skill"]), {})
        terms = skill_terms(r["skill"]) + list(r.get("aliases") or []) + list(sk.get("aliases") or [])
        years_rules.append({"skill": r["skill"], "when": int(r.get("when_required", 99)), "cap": r.get("cap", "weak"),
                            "has": sk.get("years"), "rx": [term_rx(t) for t in terms]})
    not_gaps = []
    for g in pget(profile, "not_gaps", []) or []:
        g = str(g)
        not_gaps.append(re.compile(g[1:-1], re.I) if len(g) > 2 and g.startswith("/") and g.endswith("/")
                        else re.compile(re.escape(norm(g)).replace(r"\ ", r"\s+")))
    ctx = {
        "profile": profile, "lang": lang if lang in T else "en", "today": today, "sc": sc, "families": fams,
        "fam_by_id": {f["id"]: f for f in fams},
        "include": [re.compile(r, re.I) for r in inc], "exclude": [re.compile(r, re.I) for r in exc], "off": off_rx,
        "min_level": LEVEL_RANK.get(str(pget(profile, "target.min_level", "") or "").lower().replace("staff+", "staff"),
                                    None) if pget(profile, "target.min_level") else None,
        "level_exc": set(str(x) for x in (pget(profile, "target.level_exceptions", []) or [])),
        "home": home, "region": str(region or ""),
        "home_lang": COUNTRY_LANG.get(home, ""),
        "acc_rx": re.compile("|".join(acc_terms), re.I) if acc_terms else None,
        "other_rx": re.compile("|".join(other_terms), re.I) if other_terms else None,
        "metro": [norm(m) for m in (pget(profile, "location.metro_area", []) or []) if m]
                 + ([norm(pget(profile, "location.city"))] if pget(profile, "location.city") else []),
        "metro_only": bool(pget(profile, "work_model.hybrid_onsite_only_in_metro", True)),
        "needs_sponsorship": bool(pget(profile, "eligibility.needs_sponsorship", False)),
        "spoken": spoken, "blocked": blocked,
        "soft_lang": re.compile(r"\b(or|ou|o|and/or|e/ou)\s+(" + soft_names + ")", re.I) if soft_names else None,
        "floors": floors, "fx": fx,
        "core": [term_rx(t) for t in (pget(profile, "stack.core", []) or [])],
        "frameworks": [re.compile(FRAMEWORKS[str(t).lower()], re.I) for t in (pget(profile, "stack.core", []) or [])
                       if str(t).lower() in FRAMEWORKS] + [term_rx(t) for t in (pget(profile, "stack.frameworks", []) or [])],
        "adjacent": [term_rx(t) for t in (pget(profile, "stack.adjacent", []) or [])],
        "not_primary": [term_rx(t) for t in (pget(profile, "stack.not_primary", []) or [])],
        "no_core_rule": pget(profile, "stack.no_core_rule", "other_connection"),
        "ai_section": bool(pget(profile, "ai")), "ai_ok": set(pget(profile, "ai.accepted", []) or []),
        "domains": [{"name": d.get("name"), "level": d.get("level", "some"), "rx": [term_rx(k) for k in d.get("keywords") or []]}
                    for d in (pget(profile, "domains", []) or []) if isinstance(d, dict) and d.get("name")],
        "years_rules": years_rules, "not_gaps": not_gaps,
        "prefer": names_matcher(pget(profile, "companies.prefer", [])),
        "avoid": names_matcher(pget(profile, "companies.avoid", [])),
        "gig": names_matcher(pget(profile, "companies.gig_platforms", [])),
        "cons": names_matcher(pget(profile, "companies.consultancies.list", [])),
        "cons_strong": names_matcher(pget(profile, "companies.consultancies.strong_brand", [])),
        "hold": names_matcher([h for h in (pget(profile, "companies.hold", []) or [])
                               if not (isinstance(h, dict) and parse_date(h.get("until"))
                                       and parse_date(h.get("until")) < today)]),
        "in_process": names_matcher(pget(profile, "companies.in_process", [])),
        "aliases": {company_key(k): company_key(v) for k, v in (pget(profile, "companies.aliases", {}) or {}).items()},
        "strip_words": pget(profile, "companies.strip_words", []) or [],
        "title_noise": pget(profile, "target.title_noise", []) or [],
        "exceptions": [],
        "source_priority": [s.lower() for s in (pget(profile, "volume.source_priority", []) or [])],
    }
    for e in pget(profile, "work_model.exceptions", []) or []:
        if not isinstance(e, dict):
            continue
        fl = e.get("floor") or {}
        ctx["exceptions"].append({"match": names_matcher(e.get("companies") or []), "families": set(e.get("families") or []),
                                  "allow": set(e.get("allow") or ["hybrid"]), "points": e.get("points"),
                                  "floor": (str(fl.get("currency", "")).upper(), float(fl["amount"])) if fl.get("amount") else None,
                                  "note": e.get("note", "")})
    return ctx


def ckey(ctx, name):
    k = company_key(name, ctx["strip_words"])
    return ctx["aliases"].get(k, k)


# ------------------------------------------------------------------ classification helpers
def role_of(ctx, title):
    """Family id for a title: exact title phrase (longest wins) > family `match` regex > all distinctive words."""
    t = norm(title)
    best = None
    for f in ctx["families"]:
        for ln, rx in f["phrases"]:
            if rx.search(t) and (best is None or ln > best[0]):
                best = (ln, f["id"])
    if best:
        return best[1], "phrase"
    for f in ctx["families"]:
        if any(rx.search(title) for rx in f["match"]):
            return f["id"], "match"
    cand = None
    words = set(t.split())
    for f in ctx["families"]:
        for kw in f["keywords"]:
            if all(w in words for w in kw) and (cand is None or len(kw) > cand[0] or
                                                (len(kw) == cand[0] and f["weight"] > ctx["fam_by_id"][cand[1]]["weight"])):
                cand = (len(kw), f["id"])
    if cand:
        return cand[1], "keywords"
    return None, None


def title_filter(ctx, title, role_how):
    """Return None if the title is in scope, else the reason it is out."""
    for rx in ctx["exclude"]:
        if rx.search(title):
            return "exclude_regex"
    if role_how != "phrase":
        for name, rx in ctx["off"]:
            if rx.search(title):
                return "off_scope:" + name
    if role_how:
        return None
    if ctx["include"] and any(rx.search(title) for rx in ctx["include"]):
        return None
    if not ctx["families"] and not ctx["include"]:
        return None
    return "no_family"


def count_terms(rxs, text):
    return sum(len(rx.findall(text)) for rx in rxs)


def guess_stack(ctx, title, text):
    """Unread keyword guess (scoring.md notes): core | similar | adjacent | none."""
    if not ctx["core"]:
        return "none"
    tl = title.lower()
    if any(rx.search(tl) for rx in ctx["core"]):
        return "core"
    n = count_terms(ctx["core"], text)
    sc = ctx["sc"]
    if n >= sc["stack_core_mentions"] or (n >= sc["stack_core_mentions_with_framework"]
                                          and any(rx.search(text) for rx in ctx["frameworks"])):
        return "core"
    if n >= 1:
        return "similar"
    if ctx["adjacent"] and any(rx.search(text) for rx in ctx["adjacent"]):
        return "adjacent"
    return "none"


def guess_ai(title, text):
    """Unread keyword guess: core | some | none."""
    if AI_TITLE_RX.search(title) or len(AI_RX.findall(text)) >= 6:
        return "core"
    return "some" if len(AI_RX.findall(text)) >= 2 else "none"


def text_lang(text):
    t = " " + re.sub(r"\s+", " ", text.lower()) + " "
    counts = {k: sum(t.count(w) for w in ws) for k, ws in STOPWORDS.items()}
    k = max(counts, key=counts.get)
    return k if counts[k] >= 8 else ""


def lang_required(ctx, title, text):
    """Languages the candidate does not speak that the posting requires (or is written in)."""
    out = set()
    if not ctx["blocked"]:
        return out
    codes = [c for c in ctx["blocked"] if c in LANG_NAMES]
    for seg in re.split(r"[.;:!?\n•·|]", title + "\n" + text):
        for code in codes:
            if re.search(LANG_NAMES[code], seg, re.I) and LANG_REQ.search(seg) and not LANG_SOFT.search(seg) \
                    and not (ctx["soft_lang"] and ctx["soft_lang"].search(seg)):
                out.add(code)
    for code in codes:
        if re.search(r"biling|" + LANG_NAMES[code], title, re.I) and re.search(LANG_NAMES[code], title, re.I):
            out.add(code)
    if len(text) >= 300:
        tl = text_lang(text)
        if tl and tl in ctx["blocked"]:
            out.add(tl)
    return out


def derive_eligible(ctx, j):
    loc = j.get("location") or ""
    if ctx["home"] and str(j.get("country") or "").upper() == ctx["home"]:
        return "yes"
    if ctx["acc_rx"] and ctx["acc_rx"].search(loc):
        return "yes"
    if ctx["metro"] and any(m and m in norm(loc) for m in ctx["metro"]):
        return "yes"
    c = str(j.get("country") or "").upper()
    hire = {h.upper() for h in (pget(ctx["profile"], "eligibility.hire_regions_ok", []) or [])}
    if c and c != ctx["home"] and c not in hire:
        return "no"
    if ctx["other_rx"] and ctx["other_rx"].search(loc):
        return "no"
    er = j.get("eligible_regions") or ""
    if er and ctx["acc_rx"] and ctx["acc_rx"].search(er):
        return "likely"
    return "unclear"


def is_far(ctx, j):
    if not ctx["metro_only"] or j.get("work_model") not in ("hybrid", "onsite"):
        return False
    loc = j.get("location") or ""
    if not loc.strip():
        return False
    parts = [p for p in re.split(r"[;/|]| or | ou ", loc) if p.strip()]
    generic = set(LOC_GENERIC)
    for names in COUNTRY_NAMES.values():
        for n in names:
            generic.update(norm(n).split())
    if ctx["region"]:
        generic.update(norm(ctx["region"]).split())
    if ctx["home"]:
        generic.add(ctx["home"].lower())
    for p in parts:
        np_ = norm(p)
        if any(m and m in np_ for m in ctx["metro"]):
            return False
    for p in parts:
        rest = [w for w in norm(p).replace(".", " ").split() if w not in generic]
        if rest:
            return True
    return False


CUR_RX = [("BRL", r"r\$|\bbrl\b|reais"), ("CAD", r"\bcad\b|c\$"), ("EUR", r"€|\beur\b"), ("GBP", r"£|\bgbp\b"),
          ("MXN", r"\bmxn\b"), ("USD", r"us\$|\busd\b|\$")]


def monthly(ctx, sal):
    """Salary (object or text) -> (currency, min/month, max/month) or None."""
    if not sal:
        return None
    hours = ctx["sc"]["hours_per_month"]
    if isinstance(sal, dict) and (sal.get("max") or sal.get("min")) and sal.get("currency"):
        lo, hi = float(sal.get("min") or sal.get("max")), float(sal.get("max") or sal.get("min"))
        per = sal.get("period") or "month"
        f = 1 / 12 if per == "year" else hours if per == "hour" else 1
        return str(sal["currency"]).upper(), lo * f, hi * f
    text = sal.get("text") if isinstance(sal, dict) else str(sal)
    t = (text or "").lower().replace("–", "-").replace("—", "-")
    if not re.search(r"\d", t):
        return None
    cur = next((c for c, rx in CUR_RX if re.search(rx, t)), None)
    if not cur:
        return None
    head = re.split(r"\+|b[oô]nus|bonus|equity|\(", t)[0]
    vals, any_k = [], False
    for m in re.finditer(r"(\d[\d.,]*\d|\d)\s*(k|mil)?(?![a-z])", head):
        raw, k = m.group(1), m.group(2)
        v = float(re.sub(r"[.,]", "", raw)) if re.fullmatch(r"\d{1,3}([.,]\d{3})+", raw) else float(raw.replace(",", "."))
        if k:
            v *= 1000
            any_k = True
        vals.append((v, bool(k)))
    vals = [v * 1000 if (any_k and not k and v < 1000) else v for v, k in vals][:2]
    if not vals:
        return None
    lo, hi = min(vals), max(vals)
    if re.search(r"hora|hour|/h\b|/hr", t):
        lo, hi = lo * hours, hi * hours
    elif re.search(r"\bano\b|year|/yr|anual|annual|/a\b", t):
        lo, hi = lo / 12, hi / 12
    elif not re.search(r"m[eê]s|month|mensal|/mo\b", t):
        usd = hi * ctx["fx"].get(cur, 1.0)
        if usd > ctx["sc"]["yearly_if_monthly_usd_above"]:
            lo, hi = lo / 12, hi / 12
    return cur, lo, hi


def below_floor(ctx, mr, floor_override=None):
    if not mr:
        return False
    cur, lo, hi = mr
    floors = dict(ctx["floors"])
    if floor_override:
        floors[floor_override[0]] = floor_override[1]
    if not floors:
        return False
    if cur in floors:
        return hi < floors[cur]
    if cur not in ctx["fx"]:
        return False
    hi_usd = hi * ctx["fx"][cur]
    for fc, amt in floors.items():
        if fc in ctx["fx"]:
            return hi_usd < amt * ctx["fx"][fc]
    return False


def fmt_money(cur, v):
    return f"{cur} {v / 1000:.1f}k".replace(".0k", "k")


# ------------------------------------------------------------------ loading
def load_jobs(ws, stats, sources):
    out = []
    for f in jobs_files(ws):
        try:
            d = read_json(f, {}) or {}
        except Exception as e:  # noqa: BLE001
            print(f"warning: unreadable jobs file {os.path.basename(f)}: {e}", file=sys.stderr)
            continue
        jobs = d.get("jobs") if isinstance(d, dict) else d
        jobs = jobs if isinstance(jobs, list) else []
        cov = d.get("coverage") if isinstance(d, dict) else None
        sources.append({"file": os.path.basename(f), "source": (d.get("source") if isinstance(d, dict) else "") or "",
                        "collected_at": (d.get("collected_at") if isinstance(d, dict) else "") or "",
                        "jobs": len(jobs), "coverage": cov or {}})
        for x in jobs:
            if not isinstance(x, dict):
                continue
            stats["collected"] += 1
            if not (x.get("title") and x.get("company") and x.get("url")):
                stats["invalid"] += 1
                continue
            if x.get("closed"):
                stats["closed"] += 1
                continue
            j = dict(x)
            j["id"] = str(j.get("id") or "")
            if not j["id"]:
                from common import url_id
                j["id"] = url_id(j["url"])
            j["source"] = j.get("source") or (d.get("source") if isinstance(d, dict) else "") or ""
            j["_file"] = os.path.basename(f)
            out.append(j)
    return out


def load_fit(ws):
    fit = {}
    for f in fit_files(ws):
        try:
            data = read_json(f, [])
        except Exception as e:  # noqa: BLE001
            print(f"warning: unreadable fit file {os.path.basename(f)}: {e}", file=sys.stderr)
            continue
        if isinstance(data, dict):
            data = data.get("jobs") or data.get("fit") or []
        for v in data or []:
            if isinstance(v, dict) and v.get("id"):
                prev = fit.get(str(v["id"]))
                if prev and prev.get("read") and not v.get("read"):
                    continue  # a later "unread" does not erase an earlier read
                fit[str(v["id"])] = v
    return fit


def load_companies(ws, ctx, cov=None):
    comps = {}
    cov = cov if cov is not None else {}
    rich = lambda c: (len(c.get("news") or []) + len(c.get("people") or []) + len(c.get("what") or "") / 200
                      + len(c.get("why_fit") or "") / 200)
    for f in company_files(ws):
        try:
            d = read_json(f, {}) or {}
        except Exception as e:  # noqa: BLE001
            print(f"warning: unreadable companies file {os.path.basename(f)}: {e}", file=sys.stderr)
            continue
        c0 = d.get("coverage") if isinstance(d, dict) else None
        if isinstance(c0, dict):   # optional, company-research.md: what was not read / waits for the browser / shallow
            cov["websearch_calls"] = cov.get("websearch_calls", 0) + int(c0.get("websearch_calls") or 0)
            for k in ("not_covered", "browser_queue", "shallow"):
                cov.setdefault(k, []).extend(c0.get(k) or [])
        for c in (d.get("companies") if isinstance(d, dict) else d) or []:
            if not isinstance(c, dict) or not (c.get("name") or c.get("company")):
                continue
            c = dict(c)
            c["name"] = c.get("name") or c.pop("company")
            k = ckey(ctx, c["name"])
            c["key"] = k
            prev = comps.get(k)
            if prev and rich(prev) >= rich(c):
                for kk, vv in c.items():
                    if not prev.get(kk) and vv:
                        prev[kk] = vv
                continue
            if prev:
                for kk, vv in prev.items():
                    if not c.get(kk) and vv:
                        c[kk] = vv
            comps[k] = c
            for a in c.get("aliases") or []:
                ctx["aliases"].setdefault(company_key(a, ctx["strip_words"]), k)
    return comps


# ------------------------------------------------------------------ dedupe
def source_rank(ctx, j):
    s = (j.get("source") or "").lower()
    for i, p in enumerate(ctx["source_priority"]):
        if p and p in s:
            return i
    base = len(ctx["source_priority"])
    if j.get("ats"):
        return base
    if "linkedin" in s or str(j.get("id", "")).startswith("li-"):
        return base + 1
    return base + 2


def dedupe(ctx, jobs, fit, stats):
    parent = list(range(len(jobs)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    seen = {}
    for i, j in enumerate(jobs):
        j["company_key"] = ckey(ctx, j["company"])
        keys = [("t", j["company_key"], title_key(j["title"], ctx["title_noise"])), ("id", j["id"])]
        for u in (j.get("url"), j.get("apply_url")):
            nu = norm_url(u)
            if nu:
                keys.append(("u", nu))
        for k in keys:
            if k in seen:
                union(seen[k], i)
            else:
                seen[k] = i
    groups = defaultdict(list)
    for i in range(len(jobs)):
        groups[find(i)].append(jobs[i])
    merged = []
    for g in groups.values():
        g.sort(key=lambda j: (0 if j["id"] in fit else 1, source_rank(ctx, j), 0 if j.get("jd_complete") else 1,
                              -len(json.dumps(j, ensure_ascii=False))))
        p = dict(g[0])
        ids = []
        srcs = []
        for j in g:
            if j["id"] not in ids:
                ids.append(j["id"])
            for s in str(j.get("source") or "").split(" + "):
                if s and s not in srcs:
                    srcs.append(s)
            if j is g[0]:
                continue
            for f in ("apply_url", "salary", "posted", "location", "country", "eligible_regions", "jd_path", "ats",
                      "company_slug", "applicants"):
                if not p.get(f) and j.get(f):
                    p[f] = j[f]
            if p.get("work_model") in (None, "", "unknown") and j.get("work_model") not in (None, "", "unknown"):
                p["work_model"] = j["work_model"]
            if j.get("jd_complete") and not p.get("jd_complete") and j.get("jd_path"):
                p["jd_path"], p["jd_complete"] = j["jd_path"], True
            tags = list(p.get("tags") or [])
            for t in j.get("tags") or []:
                if t not in tags:
                    tags.append(t)
            p["tags"] = tags[:9]
        p["ids"] = ids
        p["source"] = " + ".join(srcs[:3])
        stats["duplicates"] += len(g) - 1
        merged.append(p)
    return merged


# ------------------------------------------------------------------ per-job processing
def read_jd(ws, j):
    p = j.get("jd_path")
    if not p:
        return ""
    fp = os.path.join(ws, p) if not os.path.isabs(p) else p
    if not os.path.exists(fp):
        return ""
    try:
        with open(fp, encoding="utf-8", errors="replace") as f:
            return f.read(60000)
    except OSError:
        return ""


def pick(d, ids):
    for i in ids:
        if i in d:
            return d[i]
    return None


def apply_fit(ctx, j, v):
    verdict = LEGACY_VERDICT.get(v.get("verdict"), v.get("verdict"))
    j["read"] = bool(v.get("read"))
    j["verdict"] = verdict if verdict in VERDICTS else "unread"
    if not j["read"]:
        j["verdict"] = "unread"
    for f in ("why", "requirements", "beyond_rubric", "unread_reason"):
        if v.get(f):
            j[f] = str(v[f]).strip()
    if v.get("recommendation") in ("apply_now", "adjust_then_apply", "skip", "practice"):
        j["recommendation"] = v["recommendation"]
    j["connects"] = [str(x) for x in (v.get("connects") or [])][:4]
    j["gaps"] = [str(x) for x in (v.get("gaps") or [])][:5]
    if j["read"]:
        if v.get("stack") in ("central", "accepted", "no"):
            j["stack"] = v["stack"]
        if v.get("ai") in ("applied", "ml_platform", "models", "data", "none"):
            j["ai"] = v["ai"]
        if v.get("level"):
            j["level"] = v["level"]
        if v.get("eligible") in ("yes", "likely", "no", "unclear"):
            j["eligible"] = v["eligible"]
        if isinstance(v.get("languages_required"), list):
            j["languages_required"] = [str(x).lower() for x in v["languages_required"]]
        if v.get("work_model") in ("remote", "hybrid", "onsite") and j.get("work_model") in (None, "", "unknown"):
            j["work_model"] = v["work_model"]
        if v.get("salary") and not j.get("salary"):
            s = v["salary"]
            if isinstance(s, dict) and (s.get("max") or s.get("min") or s.get("text")):
                j["salary"] = s
    if v.get("open") is False:
        j["_not_open"] = True


def post_gaps(ctx, j):
    if j.get("gaps") and ctx["not_gaps"]:
        j["gaps"] = [g for g in j["gaps"] if not any(rx.search(norm(g)) or rx.search(g) for rx in ctx["not_gaps"])]
    if not j.get("gaps") or not ctx["years_rules"]:
        return
    new_gaps, cap = [], None
    for g in j["gaps"]:
        yrs = [int(m.group(1)) for m in re.finditer(r"(\d{1,2})\s*\+?\s*(?:-\s*\d+\s*)?(?:years?|yrs?|anos?|años?)", g, re.I)]
        hit = None
        for r in ctx["years_rules"]:
            if yrs and any(rx.search(g) for rx in r["rx"]):
                hit = r
                break
        if hit:
            n = max(yrs)
            rules = sorted([r for r in ctx["years_rules"] if r["skill"] == hit["skill"]], key=lambda r: -r["when"])
            for r in rules:
                if n >= r["when"]:
                    if cap is None or VERDICT_RANK.get(r["cap"], 0) < VERDICT_RANK.get(cap, 0):
                        cap = r["cap"]
                    break
            if hit.get("has") is not None:
                note = tr(ctx, "you_have").format(n=f"{hit['has']} {tr(ctx, 'years')}")
                g2 = re.sub(r":?\s*(a confirmar|to confirm|tbc)\b", " " + note, g, flags=re.I)
                g = g2 if g2 != g else (g if note in g else g + " " + note)
        new_gaps.append(g)
    j["gaps"] = new_gaps
    if cap and j.get("verdict") in ("strong", "good") and VERDICT_RANK.get(cap, 9) < VERDICT_RANK[j["verdict"]]:
        j["verdict"] = cap


def stack_caps(ctx, j, fam):
    """fit-rubric §4 safety net on read jobs whose stack is `no`."""
    if not j.get("read") or j.get("stack") != "no" or j.get("verdict") not in ("strong", "good", "weak"):
        return
    if ctx["no_core_rule"] == "drop" or (fam and fam["requires_core_stack"]):
        j["verdict"] = "no"
    elif j["verdict"] == "strong":
        j["verdict"] = "good"


def process(ctx, ws, j, fit, ov, comps):
    ids = j["ids"]
    jd = read_jd(ws, j)
    tags = " ".join(j.get("tags") or [])
    text = " ".join([j["title"], tags, jd]).lower()
    role, how = role_of(ctx, j["title"])
    j["role"] = role or "other"
    j["_role_how"] = how
    j["work_model"] = j.get("work_model") if j.get("work_model") in ("remote", "hybrid", "onsite") else "unknown"
    # keyword-level classification (replaced by the analyst's reading when there is one)
    j["stack"] = guess_stack(ctx, j["title"], text)
    j["ai"] = guess_ai(j["title"], text) if ctx["ai_section"] else "none"
    j["eligible"] = derive_eligible(ctx, j)
    v = pick(fit, ids)
    if v:
        apply_fit(ctx, j, v)
    fam = ctx["fam_by_id"].get(j["role"])
    post_gaps(ctx, j)
    stack_caps(ctx, j, fam)
    of = pick(ov.get("fit") or {}, ids)
    if of:  # the candidate's own verdict wins over the analyst's
        if of.get("verdict"):
            j["verdict"] = LEGACY_VERDICT.get(of["verdict"], of["verdict"])
        for f in ("why", "gaps", "connects"):
            if f in of:
                j[f] = of[f]
        j["verdict_by"] = "you"
    patch = pick(ov.get("patch") or {}, ids)
    if patch:
        j.update(patch)
    for f, key in (("status", "status"), ("notes", "note"), ("reasons", "reason")):
        val = pick(ov.get(f) or {}, ids)
        if val:
            j[key] = val
    if j.get("status") and j["status"] not in STATUSES:
        j["status"] = {"aplicada": "applied", "descartada": "discarded", "interesse": "saved"}.get(j["status"], "")

    # domain: read -> the analyst put it in `connects`; unread -> keyword hits in the text
    best = None
    conn_txt = " ".join(j.get("connects") or [])
    for d in ctx["domains"]:
        if j.get("read"):
            hit = bool(re.search(re.escape(norm(d["name"]).replace("_", " ")), norm(conn_txt).replace("_", " "))) \
                or any(rx.search(conn_txt) for rx in d["rx"])
        else:
            hit = count_terms(d["rx"], text) >= ctx["sc"]["domain_min_hits"]
        if hit and (best is None or (d["level"] == "deep" and best["level"] != "deep")):
            best = d
    if best:
        j["domain"] = best["name"]
    # language
    if j.get("read") and "languages_required" in j:
        lb = sorted(set(j["languages_required"]) & ctx["blocked"])
    else:
        lb = sorted(lang_required(ctx, j["title"], " ".join([jd, j.get("eligible_regions") or ""])))
    if lb:
        j["lang_block"] = lb
    tl = text_lang(jd) if len(jd) >= 300 else ""
    # flags
    exc = None
    for e in ctx["exceptions"]:
        if e["match"](j["company"]) and (not e["families"] or j["role"] in e["families"]) \
                and j["work_model"] in e["allow"] and j["eligible"] != "no":
            exc = e
            break
    mr = monthly(ctx, j.get("salary"))
    if mr:
        j["salary_month"] = [mr[0], round(mr[1]), round(mr[2])]
        if below_floor(ctx, mr, exc["floor"] if exc else None):
            j["below"] = 1
    if exc and exc["note"]:
        j["cond"] = exc["note"]
    if is_far(ctx, j) and not exc:   # a matching work_model exception lifts `far` (with its own floor)
        j["far"] = 1
    practice = bool(fam and fam.get("purpose") == "practice")   # practice families sit below the level on purpose
    if ctx["min_level"] is not None and j["role"] not in ctx["level_exc"] and not practice:
        lvl = str(j.get("level") or "").lower()
        rank = LEVEL_RANK.get(lvl)
        if lvl:
            if rank is not None and rank < ctx["min_level"] and not STAFFISH_RX.search(j["title"]):
                j["level_low"] = 1
        elif SENIORISH_RX.search(j["title"]) and not STAFFISH_RX.search(j["title"]) and ctx["min_level"] > 2:
            j["level_low"] = 1
    tagset = {str(t).lower() for t in (j.get("tags") or [])}
    if ctx["gig"](j["company"]) or "talent-pool" in tagset:
        j["gig"] = 1
    if ctx["cons"](j["company"]) or ctx["cons_strong"](j["company"]):
        j["consultancy"] = 1 if ctx["cons_strong"](j["company"]) else 2
    via = [t.split(":", 1)[1] for t in (j.get("tags") or []) if str(t).lower().startswith("via:")]
    if via:
        j["via"] = via[0]
    if fam and fam.get("purpose") == "practice":
        j["practice"] = 1
    # unread and no core stack in a text that says something about the stack: provisional penalty
    if not j.get("read") and j.get("stack") == "none" and ctx["core"] and (len(jd) > 200 or j.get("tags")):
        j["nostack"] = 1
    h = ctx["in_process"](j["company"])
    if h:
        j["hist"] = tr(ctx, "in_process").format(stage=h.get("stage", "") if isinstance(h, dict) else "")
    h = ctx["hold"](j["company"])
    if h:
        j["hold"] = tr(ctx, "hold").format(reason=h.get("reason", "") if isinstance(h, dict) else "")
    c = comps.get(j["company_key"])
    origin = str((c or {}).get("origin") or "")
    if c and origin:
        j["org"] = "local" if origin.upper() == ctx["home"] else "global"
    else:
        glob_loc = re.search(REGION_RX["global"] + "|" + REGION_RX["latam"] + "|" + REGION_RX["americas"],
                             j.get("location") or "", re.I)
        j["org"] = "global" if (glob_loc or (tl and ctx["home_lang"] and tl != ctx["home_lang"])) else "local"
    if tl:
        j["jd_lang"] = tl
    score(ctx, j, c, exc, fam)
    j["ok"] = 1 if (j.get("verdict") in ("strong", "good") and j["eligible"] != "no" and not any(
        j.get(k) for k in HARD_FLAGS) and j.get("consultancy") != 2) else 0


def score(ctx, j, comp, exc, fam):
    """Points per references/scoring.md §1; breakdown per §5 (non-zero terms, table order, '= sum → clamp')."""
    sc = ctx["sc"]
    parts = []   # (label, points); label = "<component> [value]"
    parts.append((f"role {j['role']}", fam["weight"] if fam else sc["role_unmatched"]))
    st = j.get("stack") or "none"
    sp = dict(sc["stack"])
    sp.update((sc.get("stack_by_family") or {}).get(j["role"], {}) or {})
    parts.append((f"stack {st}", int(sp.get(st, 0))))
    ai = j.get("ai") or "none"
    ai_pts = 0
    if ctx["ai_section"]:
        if j.get("read"):
            ai_pts = sc["ai"]["accepted"] if ai in ctx["ai_ok"] else 0
        else:
            ai_pts = sc["ai"]["keyword_core"] if ai == "core" else sc["ai"]["keyword_some"] if ai == "some" else 0
    parts.append((f"ai {ai}", ai_pts))
    wm = sc["work_model"].get(j["work_model"], sc["work_model"].get("unknown", 0))
    if exc and exc["points"] is not None:
        wm = exc["points"]
    parts.append((f"model {j['work_model']}", wm))
    parts.append(("global", sc["global_bonus"] if j.get("org") == "global" else 0))
    parts.append(("dossier", sc["company"]["dossier"] if comp else 0))
    parts.append(("prefer", sc["company"]["prefer"] if ctx["prefer"](j["company"]) else 0))
    if j.get("domain"):
        lvl = next((d["level"] for d in ctx["domains"] if d["name"] == j["domain"]), "some")
        parts.append((f"domain {j['domain']}", sc["domain"]["deep"] if lvl == "deep" else sc["domain"]["other"]))
    d = parse_date(j.get("posted"))
    if d:
        age = (ctx["today"] - d).days
        j["age_days"] = age
        for mx, pts in sc["recency"]:
            if age <= mx:
                parts.append(("recent", pts))
                break
    parts.append((f"eligible {j['eligible']}", sc["eligibility"].get(j["eligible"], 0)))
    if j.get("gig"):
        parts.append(("gig", sc["gig"]))
    if j.get("consultancy"):
        parts.append(("consultancy strong" if j["consultancy"] == 1 else "consultancy other",
                      sc["consultancy_strong"] if j["consultancy"] == 1 else sc["consultancy_other"]))
    if j.get("below"):
        parts.append(("below", sc["below_floor"]))
    if j.get("lang_block"):
        parts.append(("lang_block", sc["lang_block"]))
    if j.get("nostack"):
        parts.append(("unread_no_core_stack", sc["unread_no_core_stack"]))
    v = j.get("verdict")
    if v:
        vp = sc["fit"].get(v, 0)
        if v == "strong" and j.get("gaps"):
            vp = sc["fit"].get("strong_with_gaps", vp)
        parts.append((f"fit {v}", vp))
    if j.get("far"):
        parts.append(("far", sc["far"]))
    if j.get("level_low"):
        parts.append(("level_low", sc["level_low"]))
    total = int(round(sum(p for _, p in parts)))
    j["score"] = max(0, min(100, total))
    txt = " · ".join(f"{k} {'+' if p >= 0 else '−'}{abs(int(p))}" for k, p in parts if p)
    j["score_breakdown"] = f"{txt} = {total}" + (f" → {j['score']}" if j["score"] != total else "")


# ------------------------------------------------------------------ assemble
def assemble(ws, profile, today):
    ctx = build_ctx(profile, today)
    stats = Counter()
    sources = []
    company_cov = {}
    comps = load_companies(ws, ctx, company_cov)
    raw = load_jobs(ws, stats, sources)
    fit = load_fit(ws)
    ov = read_json(os.path.join(ws, "overrides.json"), {}) or {}
    merged = dedupe(ctx, raw, fit, stats)
    drop = set(str(x) for x in (ov.get("drop") or []))
    final, excluded = [], Counter()
    for j in merged:
        if drop & set(j["ids"]):
            stats["dropped"] += 1
            continue
        role, how = role_of(ctx, j["title"])
        why_out = title_filter(ctx, j["title"], how)
        keep = pick(ov.get("status") or {}, j["ids"]) or pick(ov.get("fit") or {}, j["ids"])
        if why_out and not keep:
            stats["excluded_title"] += 1
            excluded[why_out] += 1
            continue
        if ctx["avoid"](j["company"]) and not keep:   # scoring.md §2: avoid list leaves the radar
            stats["avoided"] += 1
            continue
        process(ctx, ws, j, fit, ov, comps)
        if j.pop("_not_open", False):
            stats["not_open"] += 1
            continue
        final.append(j)
    final.sort(key=lambda j: (-j["score"], -(parse_date(j.get("posted")).toordinal() if parse_date(j.get("posted")) else 0),
                              j["company"].lower()))
    # companies: dossiers + stubs for companies that only have jobs
    by_key = defaultdict(list)
    for j in final:
        by_key[j["company_key"]].append(j)
    companies = []
    for k, c in comps.items():
        js = by_key.get(k, [])
        c = dict(c, n=len([x for x in js if x["eligible"] != "no"]), n_ok=len([x for x in js if x["ok"]]),
                 top=max([x["score"] for x in js], default=0))
        companies.append(c)
    for k, js in by_key.items():
        if k not in comps:
            companies.append({"name": js[0]["company"], "key": k, "stub": 1,
                              "n": len([x for x in js if x["eligible"] != "no"]),
                              "n_ok": len([x for x in js if x["ok"]]), "top": max(x["score"] for x in js)})
    for j in final:
        j["dossier"] = 1 if j["company_key"] in comps else 0
    companies.sort(key=lambda c: (-c["n_ok"], -c["top"], c["name"].lower()))
    stats["final"] = len(final)
    stats["eligible"] = len([j for j in final if j["eligible"] != "no"])
    stats["read"] = len([j for j in final if j.get("read")])
    stats["unread"] = len(final) - stats["read"]
    stats["ok"] = len([j for j in final if j["ok"]])
    stats["companies"] = len(comps)
    return {"ctx": ctx, "jobs": final, "companies": companies, "stats": stats, "sources": sources,
            "excluded": excluded, "overrides": ov, "fit": fit, "company_coverage": company_cov}


# ------------------------------------------------------------------ outputs
# Radar job = what the mini-app shows (jobs-final.json keeps every field). Size budget ~400 KB for 700 jobs:
# no JD text, no fields the page does not use (age is computed from `posted` and meta.today), compact breakdown.
JOB_FIELDS = ["id", "alt_ids", "title", "company", "company_key", "url", "apply_url", "source", "location",
              "work_model", "salary", "salary_month", "posted", "tags", "applicants", "role",
              "dossier", "read", "verdict", "verdict_by", "stack", "ai", "eligible",
              "why", "connects", "gaps", "beyond_rubric", "unread_reason", "recommendation",
              "score", "sb", "ok", "below", "far", "lang_block", "level_low", "gig", "consultancy",
              "nostack", "practice", "via", "hist", "hold", "cond", "status", "note", "reason"]
COMPANY_FIELDS = ["name", "key", "stub", "site", "careers_url", "ats", "hq", "size", "origin", "segment", "what",
                  "why_fit", "stack", "stack_presence", "ai", "remote_policy", "hiring_signal", "news",
                  "engineering_brand", "people", "salary_signals", "red_flags", "confidence", "sources", "n", "n_ok", "top"]


SB_FROM_JOB = ("role", "stack", "ai", "model", "eligible", "fit")   # their value is the job's own field
# short keys for radar jobs (the page maps them back with data.jk); jobs-final.json keeps the full names
JOB_SHORT = {"alt_ids": "A", "title": "t", "company": "c", "company_key": "k", "url": "u", "apply_url": "au",
             "source": "so", "location": "l", "work_model": "w", "salary": "sa", "salary_month": "sm", "posted": "p",
             "tags": "tg", "applicants": "ap", "role": "r", "dossier": "d", "read": "rd", "verdict": "v",
             "verdict_by": "vb", "stack": "s", "eligible": "e", "why": "y", "connects": "cn", "gaps": "g",
             "beyond_rubric": "br", "unread_reason": "ur", "recommendation": "rc", "score": "sc", "below": "bl",
             "far": "f", "lang_block": "lb", "level_low": "ll", "gig": "gi", "consultancy": "cs", "nostack": "ns",
             "practice": "pr", "via": "vi", "hist": "hi", "hold": "ho", "cond": "co", "status": "st", "note": "n",
             "reason": "re"}


def compact_breakdown(s):
    """'role staff +28 · fit good −0 · far −60 = 104 → 100' -> 'role +28|far -60=104': the total is the job's score
    ('=raw' only when clamped) and the value of role/stack/ai/model/eligible/fit is read from the job itself."""
    txt, _, tot = str(s or "").rpartition(" = ")
    if not txt:
        txt, tot = tot, ""
    parts = []
    for p in txt.split(" · "):
        if not p:
            continue
        p = p.replace("−", "-")
        k = p.split(" ", 1)[0]
        if k in SB_FROM_JOB:
            p = k + " " + p.rsplit(" ", 1)[-1]
        parts.append(p)
    out = "|".join(parts)
    if "→" in tot:
        out += "=" + tot.split("→")[0].strip()
    return out


def radar_job(j, trim):
    o = {}
    for f in JOB_FIELDS:
        v = j.get(f)
        if f == "sb":
            v = compact_breakdown(j.get("score_breakdown"))
        if f == "alt_ids":
            v = [i for i in j["ids"] if i != j["id"]]
        if f == "apply_url" and norm_url(v) == norm_url(j.get("url")):
            continue
        if f == "salary" and isinstance(v, dict):
            v = {k: x for k, x in v.items() if x not in (None, "", 0)}
        if f == "tags":
            v = (v or [])[:6]
        if v in (None, "", [], {}, 0, False) and f not in ("score", "ok"):
            continue
        o[f] = v
    if trim and not o.get("ok") and not o.get("status"):
        # not a match and untouched by the candidate: keep the reason it fails, drop the detail
        o.pop("connects", None)
        if o.get("verdict") in ("no", "unread") or any(o.get(k) for k in HARD_FLAGS) or o.get("consultancy") == 2:
            o.pop("gaps", None)
        elif o.get("gaps"):
            o["gaps"] = o["gaps"][:3]
        if len(o.get("why", "")) > 200:
            o["why"] = o["why"][:197].rstrip() + "..."
    return o


def radar_company(c):
    o = {}
    for f in COMPANY_FIELDS:
        v = c.get(f)
        if f in ("news",):
            v = (v or [])[:5]
        if f == "people":
            v = [{k: p.get(k) for k in ("name", "title", "why", "url") if p.get(k)} for p in (v or [])[:6] if isinstance(p, dict)]
        if f == "sources":
            v = (v or [])[:5]
        if f == "stack":
            v = (v or [])[:10]
        if v in (None, "", [], {}) or (v == 0 and f not in ("n", "n_ok", "top")):
            continue
        o[f] = v
    return o


def profile_summary(profile, ctx):
    p = profile
    return {
        "alias": pget(p, "meta.alias", ""), "language": ctx["lang"],
        "mode": pget(p, "meta.mode"), "signed_off": pget(p, "meta.signed_off"), "as_of": pget(p, "meta.as_of"),
        "families": [{"id": f["id"], "label": (f["titles"] or [f["id"]])[0], "titles": f["titles"], "weight": f["weight"],
                      "purpose": f["purpose"], "requires_core_stack": f["requires_core_stack"]} for f in ctx["families"]],
        "hold": [{k: h.get(k) for k in ("company", "until") if h.get(k)}
                 for h in (pget(p, "companies.hold", []) or []) if isinstance(h, dict)
                 and not (parse_date(h.get("until")) and parse_date(h.get("until")) < ctx["today"])],
        "min_level": pget(p, "target.min_level"), "level_exceptions": sorted(ctx["level_exc"]),
        "location": {k: pget(p, "location." + k) for k in ("city", "region", "country") if pget(p, "location." + k)},
        "metro_area": pget(p, "location.metro_area", []) or [],
        "work_model_points": ctx["sc"]["work_model"],
        "hybrid_onsite_only_in_metro": ctx["metro_only"],
        "floors": pget(p, "compensation.floors", []) or [],
        "regimes_accepted": pget(p, "compensation.regimes_accepted", []) or [],
        "hire_regions_ok": pget(p, "eligibility.hire_regions_ok", []) or [],
        "stack": {k: pget(p, "stack." + k, []) for k in ("core", "adjacent", "not_primary")},
        "ai_accepted": sorted(ctx["ai_ok"]),
        "domains": [{"name": d["name"], "level": d["level"]} for d in ctx["domains"]],
        "languages": pget(p, "languages", []) or [],
        "connections": pget(p, "connections", []) or [],
        "does_not_have": pget(p, "does_not_have", []) or [],
        "prefer": pget(p, "companies.prefer", []) or [],
    }


def method_html(A, ctx):
    e = H.escape
    L = T[ctx["lang"]]
    out = [f"<h3>{e(L['m_sources'])}</h3><div class=\"tblwrap\"><table><tr>"
           + "".join(f"<th>{e(c)}</th>" for c in L["m_src_cols"]) + "</tr>"]
    for s in A["sources"]:
        out.append(f"<tr><td>{e(s['source'])}</td><td><code>{e(s['file'])}</code></td>"
                   f"<td>{e(str(s['collected_at'])[:10])}</td><td>{s['jobs']}</td></tr>")
    out.append("</table></div>")
    checked, not_cov, comp_checked = [], [], []
    for s in A["sources"]:
        cov = s.get("coverage") or {}
        checked += [x for x in cov.get("sources_checked") or [] if isinstance(x, dict)]
        not_cov += [str(x) for x in cov.get("not_covered") or []]
        comp_checked += [x for x in cov.get("companies_checked") or [] if isinstance(x, dict)]
    if comp_checked:
        out.append("<p>" + e(L["m_companies_checked"].format(
            n=len(comp_checked), m=len([c for c in comp_checked if c.get("matched")]))) + "</p>")
    if checked:
        out.append(f"<h3>{e(L['m_checked'])}</h3><div class=\"tblwrap\"><table><tr>"
                   + "".join(f"<th>{e(c)}</th>" for c in L["m_chk_cols"]) + "</tr>")
        for c in checked:
            name = e(c.get("source", ""))
            if str(c.get("url", "")).startswith("http"):
                name = f"<a href=\"{e(c['url'])}\" target=\"_blank\" rel=\"noopener\">{name}</a>"
            out.append(f"<tr><td>{name}</td><td>{e(c.get('verdict', ''))}</td><td>{e(c.get('note', ''))}</td></tr>")
        out.append("</table></div>")
    if not_cov:
        out.append(f"<h3>{e(L['m_not_covered'])}</h3><ul>" + "".join(f"<li>{e(x)}</li>" for x in dict.fromkeys(not_cov)) + "</ul>")
    cc = A.get("company_coverage") or {}
    if cc.get("browser_queue") or cc.get("shallow") or cc.get("not_covered"):
        out.append(f"<h3>{e(L['m_company_cov'])}</h3>")
        if cc.get("websearch_calls"):
            out.append(f"<p>{e(L['m_websearch'].format(n=cc['websearch_calls']))}</p>")
        if cc.get("browser_queue"):
            out.append(f"<h4>{e(L['m_browser_queue'])}</h4><ul>")
            for q in cc["browser_queue"]:
                q = q if isinstance(q, dict) else {"company": str(q)}
                u = str(q.get("url") or "")
                link = f" · <a href=\"{e(u)}\" target=\"_blank\" rel=\"noopener\">{e(u[:80])}</a>" if u.startswith("http") else ""
                out.append(f"<li><b>{e(q.get('company', ''))}</b>{link}{(' — ' + e(q['why'])) if q.get('why') else ''}</li>")
            out.append("</ul>")
        if cc.get("shallow"):
            out.append(f"<h4>{e(L['m_shallow'])}</h4><p>" + e(", ".join(dict.fromkeys(str(x) for x in cc["shallow"]))) + "</p>")
        if cc.get("not_covered"):
            out.append(f"<h4>{e(L['m_not_covered'])}</h4><ul>"
                       + "".join(f"<li>{e(x)}</li>" for x in dict.fromkeys(str(x) for x in cc["not_covered"])) + "</ul>")
    st = A["stats"]
    out.append(f"<h3>{e(L['m_pipeline'])}</h3><div class=\"tblwrap\"><table>")
    for k, lbl in L["m_pipe"]:
        out.append(f"<tr><td>{st.get(k, 0)}</td><td>{e(lbl)}</td></tr>")
    out.append("</table></div>")
    out.append(f"<h3>{e(L['m_rubric'])}</h3><p>{e(L['m_rubric_p'])}</p><ul>"
               + "".join(f"<li><b>{e(T[ctx['lang']]['verdict'][k])}</b>: {e(v)}</li>" for k, v in L["m_verdicts"].items())
               + "</ul>")
    conns = pget(ctx["profile"], "connections", []) or []
    if conns:
        out.append(f"<h4>{e(L['m_connections'])}</h4><ul>" + "".join(f"<li>{e(c)}</li>" for c in conns) + "</ul>")
    sc = ctx["sc"]
    byfam = "; ".join(f"{fid}: " + ", ".join(f"{k} {v}" for k, v in m.items())
                      for fid, m in (sc.get("stack_by_family") or {}).items() if isinstance(m, dict))
    vals = {
        "role": ", ".join(f"{f['id']} {f['weight']}" for f in ctx["families"]) + f"; role_unmatched {sc['role_unmatched']}",
        "stack": " / ".join(f"{k} {v}" for k, v in sc["stack"].items()) + (f" ({byfam})" if byfam else ""),
        "ai": (f"{sc['ai']['accepted']} · {sc['ai']['keyword_core']} / {sc['ai']['keyword_some']}" if ctx["ai_section"] else "0"),
        "model": " / ".join(f"{k} {v}" for k, v in sc["work_model"].items())
                 + "".join(f"; {', '.join(sorted(x['allow']))} = {x['points']}" for x in ctx["exceptions"] if x["points"] is not None),
        "global": f"+{sc['global_bonus']}", "dossier": f"+{sc['company']['dossier']}", "prefer": f"+{sc['company']['prefer']}",
        "domain": " / ".join(f"{k} +{v}" for k, v in sc["domain"].items()),
        "recent": " / ".join(f"≤{d}d +{p}" for d, p in sc["recency"]),
        "eligible": " / ".join(f"{k} {v}" for k, v in sc["eligibility"].items()),
        "gig": str(sc["gig"]), "consultancy": f"{sc['consultancy_strong']} / {sc['consultancy_other']}",
        "below": str(sc["below_floor"]), "lang_block": str(sc["lang_block"]),
        "unread_no_core_stack": str(sc["unread_no_core_stack"]),
        "fit": " / ".join(f"{k} {v:+d}" for k, v in sc["fit"].items()),
        "far": str(sc["far"]), "level_low": str(sc["level_low"]),
    }
    out.append(f"<h3>{e(L['m_scoring'])}</h3><div class=\"tblwrap\"><table><tr>"
               + "".join(f"<th>{e(c)}</th>" for c in L["m_sc_cols"]) + "</tr>")
    for k, rule in SCORE_ROWS[ctx["lang"]]:
        out.append(f"<tr><td><code>{e(k)}</code></td><td>{e(rule)}</td><td>{e(vals.get(k, ''))}</td></tr>")
    out.append("</table></div>")
    out.append(f"<h3>{e(L['m_hard'])}</h3><ul>" + "".join(f"<li>{e(x)}</li>" for x in L["m_hard_list"]) + "</ul>")
    jobs = A["jobs"]
    lim = {"unknown_wm": len([j for j in jobs if j["work_model"] == "unknown"]),
           "no_salary": len([j for j in jobs if not j.get("salary_month")]),
           "unread": len([j for j in jobs if not j.get("read")]),
           "beyond": len([j for j in jobs if j.get("beyond_rubric")]),
           "unclear": len([j for j in jobs if j["eligible"] == "unclear"])}
    out.append(f"<h3>{e(L['m_limits'])}</h3><ul>" + "".join(f"<li>{lim[k]} {e(lbl)}</li>" for k, lbl in L["m_lim"])
               + f"</ul><p>{e(L['m_lim_p'])}</p>")
    return "".join(out)


def shortlist_md(A, ctx, top_n):
    L = T[ctx["lang"]]
    jobs = A["jobs"]
    alias = pget(ctx["profile"], "meta.alias", "")
    pool = [j for j in jobs if j["ok"] and j["eligible"] != "no" and not j.get("hold")
            and j.get("status") not in ("discarded", "rejected", "applied", "interviewing", "offer")][:top_n]
    by_co = defaultdict(list)
    for j in pool:
        by_co[j["company_key"]].append(j)
    cmap = {c["key"]: c for c in A["companies"]}
    out = [f"# {L['shortlist']} — {alias}", "",
           f"{L['generated']} {now_iso()[:16].replace('T', ' ')} · {L['ref_date']} {ctx['today'].isoformat()}", "",
           L["rules_line"].format(n=top_n), ""]
    if not pool:
        out += [L["none"], ""]
    order = sorted(by_co, key=lambda k: -max(j["score"] for j in by_co[k]))
    for k in order:
        js = by_co[k]
        c = cmap.get(k, {})
        out.append(f"## {js[0]['company']} ({len(js)})")
        if c.get("what"):
            out.append("")
            out.append(f"_{c['what']}_" + (f" — {c['hiring_signal']}" if c.get("hiring_signal") else ""))
        out.append("")
        for j in js:
            sal = ""
            if j.get("salary_month"):
                cur, lo, hi = j["salary_month"]
                sal = f" · {fmt_money(cur, lo)}–{fmt_money(cur, hi)}/m"
            out.append(f"- **[{j['score']}] {j['title']}** — {j.get('location') or '?'} · "
                       f"{L['wm'].get(j['work_model'], j['work_model'])}{sal} · {L['verdict'].get(j.get('verdict') or '', '')}")
            if j.get("why"):
                out.append(f"  - {j['why']}")
            if j.get("connects"):
                out.append(f"  - {L['connects']}: " + "; ".join(j["connects"]))
            if j.get("gaps"):
                out.append(f"  - {L['gaps']}: " + "; ".join(j["gaps"]))
            if j.get("cond"):
                out.append(f"  - {j['cond']}")
            links = f"[{L['posting']}]({j['url']})"
            if j.get("apply_url") and norm_url(j["apply_url"]) != norm_url(j["url"]):
                links += f" · [{L['apply']}]({j['apply_url']})"
            out.append(f"  - {links} · id `{j['id']}` · {j['score_breakdown']}")
        out.append("")
    prog = [j for j in jobs if j.get("status") in ("applied", "interviewing", "offer")]
    if prog:
        out += [f"## {L['progress']}", ""] + [
            f"- {j['company']} — {j['title']} ({L['status'].get(j['status'], j['status'])}) · id `{j['id']}`" for j in prog] + [""]
    hold = [j for j in jobs if j.get("hold") and j["ok"]]
    if hold:
        out += [f"## {L['on_hold']}", ""] + [f"- {j['company']} — {j['title']} · {j['hold']} · id `{j['id']}`" for j in hold] + [""]
    return "\n".join(out)


def radar_data(A, ctx, profile):
    trim = bool(pget(profile, "volume.radar_trim", True))
    st = A["stats"]
    return {
        "meta": {"generated": now_iso(), "today": ctx["today"].isoformat(), "language": ctx["lang"],
                 "alias": pget(profile, "meta.alias", ""), "schema_version": 1,
                 "counts": {k: st.get(k, 0) for k in ("collected", "duplicates", "final", "eligible", "read", "ok", "companies")},
                 "sources": [{"source": s["source"], "file": s["file"], "jobs": s["jobs"]} for s in A["sources"]]},
        "profile_summary": profile_summary(profile, ctx),
        "jk": {v: k for k, v in JOB_SHORT.items()},
        "jobs": [{JOB_SHORT.get(k, k): v for k, v in radar_job(j, trim).items()} for j in A["jobs"]],
        "companies": [radar_company(c) for c in A["companies"]],
        "method": method_html(A, ctx),
    }


def final_job(j):
    o = {k: v for k, v in j.items() if not k.startswith("_")}
    return o


def cmd_build(ws, today, top, quiet=False):
    profile = load_profile(ws)
    A = assemble(ws, profile, today)
    ctx = A["ctx"]
    top_n = top or int(pget(profile, "volume.shortlist_size", 40) or 40)
    out = os.path.join(ws, "out")
    write_json(os.path.join(out, "jobs-final.json"), [final_job(j) for j in A["jobs"]])
    data = radar_data(A, ctx, profile)
    with open(TEMPLATE, encoding="utf-8") as f:
        tpl = f.read()
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    if "__DATA__" not in tpl:
        die("template has no __DATA__ placeholder")
    write_text(os.path.join(out, "radar.html"), tpl.replace("__DATA__", blob, 1))
    write_text(os.path.join(out, "shortlist.md"), shortlist_md(A, ctx, top_n))
    if not quiet:
        print_stats(A)
        print(f"wrote out/jobs-final.json, out/radar.html ({os.path.getsize(os.path.join(out, 'radar.html')) // 1024} KB), "
              f"out/shortlist.md")
    return A


def print_stats(A):
    st = A["stats"]
    jobs = A["jobs"]
    print("pipeline:", ", ".join(f"{k} {st.get(k, 0)}" for k in (
        "collected", "invalid", "closed", "duplicates", "dropped", "excluded_title", "avoided", "not_open", "final", "eligible",
        "read", "unread", "ok", "companies")))
    if A["excluded"]:
        print("excluded by title:", dict(A["excluded"]))
    print("verdict:", dict(Counter(j.get("verdict") or "-" for j in jobs)))
    print("role:", dict(Counter(j["role"] for j in jobs)))
    print("work_model:", dict(Counter(j["work_model"] for j in jobs)), "| eligible:", dict(Counter(j["eligible"] for j in jobs)))
    flags = Counter()
    for j in jobs:
        for k in ("below", "far", "lang_block", "level_low", "gig", "nostack", "practice", "hold", "hist"):
            if j.get(k):
                flags[k] += 1
        if j.get("consultancy"):
            flags[f"consultancy{j['consultancy']}"] += 1
    print("flags:", dict(flags))
    print("status:", dict(Counter(j["status"] for j in jobs if j.get("status"))))
    print("sources:", ", ".join(f"{s['file']} ({s['jobs']})" for s in A["sources"]))


# ------------------------------------------------------------------ rubric
def rubric_md(profile):
    p = profile
    lang = pget(p, "meta.language", "en")
    L = []
    add = L.append
    add(f"# Reading rubric — {pget(p, 'meta.alias', 'candidate')}")
    add("")
    add("Generated by `build_radar.py rubric` from profile.yaml. Read the candidate's CV (cv/cv.md) in full before the "
        "first posting. Then read EVERY posting in full against the CV and this rubric. Be strict: when in doubt, the "
        "lower verdict. A famous company never raises a verdict.")
    add("")
    add("## Who the candidate is (no private data)")
    fams = pget(p, "target.role_families", []) or []
    if fams:
        add("Target role families (id: titles):")
        for f in fams:
            extra = " — only when the core stack is central or accepted" if f.get("requires_core_stack") else ""
            add(f"- `{f.get('id')}`: {', '.join(f.get('titles') or [])}{extra}")
    if pget(p, "target.min_level"):
        add(f"- Target level: {pget(p, 'target.min_level')} (families that pass even if the posting says senior: "
            f"{', '.join(pget(p, 'target.level_exceptions', []) or []) or 'none'})")
    if pget(p, "target.off_scope"):
        add(f"- Out of scope: {', '.join(pget(p, 'target.off_scope'))}")
    st = pget(p, "stack", {}) or {}
    if st:
        add(f"- Core stack (the job must be centered on it; polyglot including it is fine): {', '.join(st.get('core') or [])}")
        if st.get("adjacent"):
            add(f"- Adjacent (counts as similar): {', '.join(st['adjacent'])}")
        if st.get("not_primary"):
            add(f"- Main stack like this means `stack: no`: {', '.join(st['not_primary'])}")
        rule = st.get("no_core_rule", "other_connection")
        add("- Without the core stack: " + ("the job is out (`verdict: no`)." if rule == "drop" else
            "only `good` or better if there is another real connection from the list below."))
    ai = pget(p, "ai", {}) or {}
    if ai:
        add(f"- AI: accepted kinds {', '.join(ai.get('accepted') or []) or '-'}; not their field: "
            f"{', '.join(ai.get('rejected') or []) or '-'} (applied = building products with LLMs/agents/RAG/MCP; "
            "ml_platform = training/serving infra; models = research/training; data = data engineering)")
    doms = pget(p, "domains", []) or []
    if doms:
        add("- Domains: " + "; ".join(f"{d.get('name')} ({d.get('level', 'some')})" for d in doms))
    langs = pget(p, "languages", []) or []
    if langs:
        add("- Languages: " + "; ".join(f"{l.get('lang')} {l.get('level')}" for l in langs if isinstance(l, dict)))
    add("")
    add("## What the candidate has")
    for s in pget(p, "skills", []) or []:
        if isinstance(s, dict):
            hid = " (true even if the CV does not show it; never list it as a gap)" if s.get("hidden_from_cv") else ""
            yrs = f" — {s['years']} year(s)" if s.get("years") is not None else ""
            add(f"- {s.get('name')}{yrs}{hid}")
    add("")
    add("## What the candidate does NOT have (do not presume it)")
    for s in pget(p, "does_not_have", []) or []:
        add(f"- {s}")
    ng = pget(p, "not_gaps", []) or []
    if ng:
        add("")
        add("## Never a gap (the build also removes these from `gaps`)")
        for s in ng:
            add(f"- {s}")
    yr = pget(p, "years_rules", []) or []
    if yr:
        add("")
        add("## Years rules (the build applies them; write the required years literally in `gaps`)")
        for r in yr:
            add(f"- posting requires {r.get('when_required')}+ years of {r.get('skill')} -> at most `{r.get('cap')}`")
    add("")
    add("## Connections that count")
    for c in pget(p, "connections", []) or []:
        add(f"- {c}")
    add("")
    add("## Verdicts")
    add("- `strong`: two or more connections and no mandatory requirement missing.")
    add("- `good`: one strong connection; gaps are workable (\"nice to have\", \"or similar\", polyglot stack that accepts the core one).")
    add("- `weak`: tangential, or one mandatory requirement is missing.")
    add("- `no`: no connection, or the center of the job is outside the candidate's field (see out of scope, AI kinds "
        "not theirs, a main stack they ruled out, quota-carrying presales, level clearly below target).")
    add("- `unread`: the posting did not open (login wall, bot challenge, 404). Set `read: false` and `unread_reason`.")
    add("")
    add("Do NOT downgrade for work model, location, salary, consultancy or language: the build applies those rules from "
        "the profile. Report the facts in the fields (`work_model`, `eligible`, `salary`, `languages_required`). "
        "If you apply anything stricter than this rubric, say it in `beyond_rubric`.")
    add("")
    add("## Output: data/fit/fit-NN.json (a JSON list, one object per posting; same NN as the batch)")
    add("```json")
    add(json.dumps({"id": "…", "read": True, "open": True, "verdict": "strong|good|weak|no|unread",
                    "stack": "central|accepted|no", "ai": "applied|ml_platform|models|data|none",
                    "level": "staff+|senior|mid|management|other", "work_model": "remote|hybrid|onsite|unknown",
                    "eligible": "yes|likely|no|unclear", "languages_required": ["es"],
                    "salary": {"currency": "USD", "min": 0, "max": 0, "period": "month", "text": ""},
                    "connects": ["≤4 items, from the posting"], "gaps": ["≤5 items, from the posting"],
                    "requirements": "one literal line", "why": f"two sentences to the candidate, in {lang}",
                    "beyond_rubric": None, "recommendation": "apply_now|adjust_then_apply|skip|practice",
                    "unread_reason": None}, ensure_ascii=False, indent=2))
    add("```")
    add(f"- `why` is written TO the candidate, in **{lang}**; `connects`/`gaps` only from what the posting says.")
    add("- `open: false` when the posting is closed (it leaves the radar); `open: null` when you could not tell. "
        "Unknown = `null`, never invented.")
    add("- Unread: `read: false`, `verdict: unread`, judgment fields `null`, `unread_reason` starting with one of "
        "`challenge`, `login`, `not_found`, `empty`, `timeout`, `forbidden_source`.")
    add("- Full method: the skill's references/fit-rubric.md.")
    add("- Save the file every ~10 postings and validate it parses as JSON.")
    add("")
    return "\n".join(L)


# ------------------------------------------------------------------ cli
def main(argv=None):
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rubric", help="write <ws>/rubric.md from the profile")
    r.add_argument("ws")
    b = sub.add_parser("build", help="merge, score and write out/")
    b.add_argument("ws")
    b.add_argument("--today", help="reference date YYYY-MM-DD (default: today)")
    b.add_argument("--top", type=int, help="shortlist size (default: profile.volume.shortlist_size or 40)")
    b.add_argument("--quiet", action="store_true")
    s = sub.add_parser("stats", help="print counts, write nothing")
    s.add_argument("ws")
    s.add_argument("--today")
    a = ap.parse_args(argv)
    ws = ws_arg(a.ws)
    if a.cmd == "rubric":
        write_text(os.path.join(ws, "rubric.md"), rubric_md(load_profile(ws)))
        print("wrote rubric.md")
    elif a.cmd == "build":
        cmd_build(ws, today_date(a.today), a.top, a.quiet)
    else:
        A = assemble(ws, load_profile(ws), today_date(a.today))
        print_stats(A)


if __name__ == "__main__":
    main()
