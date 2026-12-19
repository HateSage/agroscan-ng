"""AgroScan-NG — agricultural assistant for Nigerian farmers.

Symptom knowledge-base diagnosis from described symptoms (NOT camera
ML / image recognition), local-language advice template phrases,
market price comparison net of transport, and weather-based farming
advice rules. Stdlib only, fully offline. Not a substitute for
agricultural extension officers.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

# ---------------------------------------------------------------- knowledge base

@dataclass(frozen=True)
class Condition:
    name: str
    crop: str
    kind: str  # disease | pest
    keywords: tuple[str, ...]  # symptom phrases, matched in farmer's text
    severity: str  # low | medium | high
    treatment: tuple[str, ...]
    prevention: tuple[str, ...]


KNOWLEDGE_BASE: tuple[Condition, ...] = (
    Condition(
        "Cassava Mosaic Disease", "cassava", "disease",
        ("mosaic", "yellow green pattern", "leaf curl", "curled", "twisted",
         "stunted", "small leaves", "mottled", "patchy yellow"),
        "high",
        ("Uproot and burn badly infected plants; no cure for infected stand.",
         "Do not take stem cuttings from infected plants for next planting.",
         "Control whitefly vectors; avoid planting next to old infected cassava."),
        ("Plant CMD-resistant varieties (e.g. TME 419, TMS-series) from clean stems.",
         "Inspect fields weekly in first 3 months and rogue early infections."),
    ),
    Condition(
        "Maize Streak Virus", "maize", "disease",
        ("streak", "thin yellow lines", "yellow stripes along leaf", "pale stripes",
         "stunted maize", "narrow leaves"),
        "high",
        ("Remove and destroy heavily streaked young plants.",
         "No chemical cure; protect remaining stand from leafhopper vectors.",
         "Replant gaps early with resistant seed if stand loss is severe."),
        ("Use streak-resistant maize hybrids.", "Plant early with first rains; avoid late planting."),
    ),
    Condition(
        "Fall Armyworm", "maize", "pest",
        ("armyworm", "caterpillar", "worm in the funnel", "holes in leaves", "windowpane",
         "frass", "sawdust droppings", "eaten leaves", "ragged leaves"),
        "high",
        ("Scout whorls early morning; hand-pick and crush larvae on small plots.",
         "Apply neem seed extract or recommended biopesticide into the whorl.",
         "If infestation is heavy, use a registered insecticide per label, targeting whorls."),
        ("Plant early and uniformly.", "Intercrop with legumes; keep field free of grass weeds."),
    ),
    Condition(
        "Tomato Late Blight", "tomato", "disease",
        ("late blight", "water soaked spots", "water-soaked", "white mould under leaf",
         "white mold", "black patches on fruit", "rotting fruit", "wilting in rain"),
        "high",
        ("Remove infected leaves/fruit and bury or burn away from field.",
         "Apply copper-based or registered fungicide per label, repeat after rain.",
         "Improve airflow: stake plants, prune lower leaves, avoid overhead watering."),
        ("Rotate away from tomato/pepper/potato for 2 seasons.",
         "Mulch to stop soil splash; water at base in the morning."),
    ),
    Condition(
        "Yam Anthracnose", "yam", "disease",
        ("anthracnose", "black spots on leaves", "leaf blight yam", "dieback",
         "blackened vines", "sunken spots"),
        "medium",
        ("Cut out and burn infected vines.", "Apply registered fungicide per label during wet spells."),
        ("Use clean seed yam from healthy stands.", "Stake vines off wet soil; rotate fields."),
    ),
    Condition(
        "Rice Blast", "rice", "disease",
        ("blast", "diamond spots", "eye shaped spots", "eye-shaped", "neck rot",
         "empty panicles", "grey spots", "gray spots"),
        "high",
        ("Drain field briefly if neck blast is spreading; avoid excess nitrogen.",
         "Apply registered fungicide per label at panicle emergence."),
        ("Use blast-resistant varieties.", "Split nitrogen application; avoid late heavy urea."),
    ),
    Condition(
        "Cocoa Black Pod", "cocoa", "disease",
        ("black pod", "pod turning black", "chocolate brown pod", "rotten pod",
         "white growth on pod", "mummified pod"),
        "high",
        ("Harvest and remove all black/mummified pods; bury away from trees.",
         "Apply copper fungicide per label through rainy season.",
         "Prune canopy for airflow and light."),
        ("Regular sanitation harvest every 2 weeks in rains.",
         "Keep shade moderate; clear undergrowth around trunks."),
    ),
    Condition(
        "Cassava Bacterial Blight", "cassava", "disease",
        ("angular spots", "water soaked leaf spots", "gum on stem", "wilting cassava",
         "leaf blight cassava", "dieback cassava"),
        "medium",
        ("Prune infected shoots below symptoms and burn them.",
         "Disinfect cutlass between plants; avoid working wet fields."),
        ("Plant clean cuttings from blight-free fields.", "Rotate and bury crop debris."),
    ),
)

# Template phrases per severity — short template one-liners, not full translations.
ADVICE_TEMPLATES: dict[str, dict[str, str]] = {
    "high": {
        "pidgin": "This one serious o — act today, no wait till tomorrow.",
        "yoruba": "Eleyi lewu — e tete se ise loni, e ma duro.",
        "hausa": "Wannan mai tsanani ne — ku yi aiki yau, kada ku jira.",
        "igbo": "Nke a di njọ — mee ihe taa, echela echi.",
    },
    "medium": {
        "pidgin": "E dey bad but you fit control am if you act this week.",
        "yoruba": "Ko ti buru ju — e se ise ni ose yii.",
        "hausa": "Ba shi da tsanani sosai — ku yi aiki a wannan mako.",
        "igbo": "Ọ ka nwere ike ịchịkwa ya ma i mee ihe n'izu a.",
    },
    "low": {
        "pidgin": "No panic — watch am well and follow the steps.",
        "yoruba": "E ma beru — e maa wo o, e tele awon igbese naa.",
        "hausa": "Kada ku damu — ku lura, ku bi matakan.",
        "igbo": "Atụla ụjọ — lee ya anya, soro usoro ndị a.",
    },
}


@dataclass
class Diagnosis:
    condition: Condition
    confidence: float  # 0-1
    matched: list[str]

    def advice(self, lang: str = "pidgin") -> str:
        return ADVICE_TEMPLATES[self.condition.severity][lang]


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", text.lower()).strip()


def diagnose(crop: str, symptom_text: str, top_n: int = 3) -> list[Diagnosis]:
    """Rank knowledge-base conditions for `crop` by symptom keyword matches."""
    crop = crop.strip().lower()
    text = " " + _normalize(symptom_text) + " "
    results: list[Diagnosis] = []
    for cond in KNOWLEDGE_BASE:
        if cond.crop != crop:
            continue
        matched = [kw for kw in cond.keywords if _normalize(kw) in text]
        if not matched:
            continue
        # Confidence: share of the condition's symptom set matched,
        # with diminishing returns so 3+ strong matches read as high.
        raw = len(matched) / max(3, len(cond.keywords) * 0.6)
        confidence = round(min(0.95, raw), 2)
        results.append(Diagnosis(cond, confidence, matched))
    results.sort(key=lambda d: (-d.confidence, -len(d.matched), d.condition.name))
    return results[:top_n]


# ---------------------------------------------------------------- market prices
# Illustrative price table (₦ per 50kg bag unless noted). Prices move weekly;
# treat as a comparison framework, verify before travelling.
MARKET_PRICES: dict[str, dict[str, float]] = {
    "garri":   {"Mile 12 (Lagos)": 62000, "Bodija (Ibadan)": 54000, "Onitsha Main": 58000, "Ariaria (Aba)": 56000},
    "maize":   {"Mile 12 (Lagos)": 48000, "Bodija (Ibadan)": 41000, "Onitsha Main": 46000, "Dawanau (Kano)": 38000},
    "yam":     {"Mile 12 (Lagos)": 95000, "Bodija (Ibadan)": 82000, "Onitsha Main": 90000, "Zaki Biam (Benue)": 68000},
    "rice":    {"Mile 12 (Lagos)": 78000, "Bodija (Ibadan)": 72000, "Onitsha Main": 74000, "Dawanau (Kano)": 69000},
    "tomato":  {"Mile 12 (Lagos)": 38000, "Bodija (Ibadan)": 30000, "Onitsha Main": 34000, "Dawanau (Kano)": 24000},
    "cassava": {"Mile 12 (Lagos)": 35000, "Bodija (Ibadan)": 29000, "Onitsha Main": 32000, "Ariaria (Aba)": 30000},
}


@dataclass
class MarketOption:
    market: str
    price_per_bag: float
    transport_per_bag: float
    net_per_bag: float
    total_net: float


def best_markets(produce: str, bags: int, transport_per_bag: dict[str, float]) -> list[MarketOption]:
    """Rank markets by net return per bag after transport cost."""
    key = produce.strip().lower()
    if key not in MARKET_PRICES:
        raise ValueError(f"no price data for {produce!r}; known: {sorted(MARKET_PRICES)}")
    if bags <= 0:
        raise ValueError("bags must be positive")
    options = []
    for market, price in MARKET_PRICES[key].items():
        transport = float(transport_per_bag.get(market, 0.0))
        net = price - transport
        options.append(MarketOption(market, price, transport, net, net * bags))
    options.sort(key=lambda o: -o.net_per_bag)
    return options


# ---------------------------------------------------------------- weather rules

def weather_advice(rain_mm: float, temp_c: float, crop: str = "") -> list[str]:
    """Rule-based farming actions from a simple forecast."""
    if rain_mm < 0:
        raise ValueError("rain_mm cannot be negative")
    advice: list[str] = []
    crop = crop.strip().lower()
    if rain_mm >= 30:
        advice.append("Heavy rain expected: clear drainage channels, postpone fertilizer "
                      "application (it will wash away), and delay spraying.")
        if crop in {"tomato", "cocoa", "yam"}:
            advice.append(f"Wet spell raises fungal risk on {crop}: scout daily and "
                          "remove infected material promptly.")
    elif rain_mm >= 10:
        advice.append("Good planting rain: sow/ transplant after rain, soil moisture is favourable.")
        advice.append("Apply fertilizer 2-3 days after rain once soil is moist, not waterlogged.")
    elif rain_mm >= 2:
        advice.append("Light rain: mulch to conserve moisture; irrigate seedlings if soil dries.")
    else:
        advice.append("Dry spell: irrigate early morning, mulch heavily, postpone transplanting.")
    if temp_c >= 36:
        advice.append("Extreme heat: shade nurseries, water in evening, avoid midday spraying.")
    elif temp_c <= 18:
        advice.append("Cool weather: germination will be slow; delay sowing heat-loving crops.")
    if crop == "cassava" and rain_mm >= 10:
        advice.append("Cassava: avoid harvesting in waterlogged soil — roots rot quickly after lifting.")
    return advice


def naira(x: float) -> str:
    return f"₦{x:,.0f}"


if __name__ == "__main__":
    print("AgroScan-NG demo — farmer in Oyo State, cassava wahala")
    symptoms = ("My cassava leaves don dey show yellow green pattern, leaves dey curled "
                "and twisted, plant stunted with small leaves and mottled patches")
    print(f'Farmer says: "{symptoms}"')
    results = diagnose("cassava", symptoms)
    for d in results:
        c = d.condition
        print(f"\nDiagnosis: {c.name} ({c.kind}, severity {c.severity}) "
              f"— confidence {d.confidence:.0%}, matched {d.matched}")
        print(f"  Pidgin: {d.advice('pidgin')}")
        print(f"  Yoruba: {d.advice('yoruba')}")
        print("  Treatment:")
        for step in c.treatment:
            print(f"    - {step}")
        print("  Prevention:")
        for step in c.prevention:
            print(f"    - {step}")

    print("\nWeather: 35mm rain, 29°C forecast for cassava")
    for a in weather_advice(35, 29, "cassava"):
        print(f"  - {a}")

    print("\nSelling 20 bags of garri — where net money pass?")
    transport = {"Mile 12 (Lagos)": 6500, "Bodija (Ibadan)": 1800,
                 "Onitsha Main": 9000, "Ariaria (Aba)": 8500}
    for o in best_markets("garri", 20, transport):
        print(f"  {o.market}: price {naira(o.price_per_bag)} - transport "
              f"{naira(o.transport_per_bag)} = net {naira(o.net_per_bag)}/bag, "
              f"total {naira(o.total_net)}")
    best = best_markets("garri", 20, transport)[0]
    print(f"Best market: {best.market} at {naira(best.net_per_bag)}/bag net "
          f"({naira(best.total_net)} for 20 bags).")
