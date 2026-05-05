# 🛡️ ArbetslivAI — AI för ett friskt, säkert och hållbart arbetsliv

> Hackathon 2026 · Projekt av **Yoseph Berhane**

![ArbetslivAI](arbetslivAI.png)

---

## Vad är ArbetslivAI?

ArbetslivAI är ett lokalt AI-verktyg som hjälper HR-chefer, skyddsombud och arbetsmiljöansvariga att:

- **Analysera sjukskrivningsmönster** – identifiera avdelningar med hög risk och stigande trend
- **Tolka skyddsrondsrapporter** – omvandla rå-observationer till en prioriterad riskmatris
- **Få konkreta åtgärdsförslag** – AI-genererade rekommendationer anpassade för svensk arbetsrätt
- **Ställa följdfrågor** – en inbyggd chatt med kontext från senaste analysen

All AI körs **helt lokalt** via [Ollama](https://ollama.com). Ingen data skickas till molnet.

---

## Demo — snabbstart

### 1. Installera beroenden

```bash
pip install streamlit plotly pandas ollama
```

### 2. Starta Ollama och ladda ner modellen

```bash
ollama serve
ollama pull jobautomation/OpenEuroLLM-Swedish
```

### 3. Starta appen

```bash
cd hackathon-arbetsliv
streamlit run app.py
```

Appen öppnas på **http://localhost:8501**

---

## Funktioner

| Flik | Innehåll |
|------|----------|
| 🏠 **Dashboard** | KPI-kort (sjukskrivningsgrad, kostnad, kritiska risker) + snabbdiagram |
| 📊 **Sjukskrivningar** | Ladda upp CSV eller testa exempeldata · Stapeldiagram med trend · Bubbeldiagram · AI-analys |
| ⚠️ **Skyddsronder** | Ladda upp .txt-rapport eller testa exempeldata · Riskmatris · Kategorifördelning · AI-analys |
| 💬 **AI-Chatt** | Ställ följdfrågor om senaste analysen · Full chatthistorik · Rensa-knapp |

---

## Exempelfiler

| Fil | Beskrivning |
|-----|-------------|
| `sick_leave_data.csv` | 8 avdelningar med sjukskrivningsgrad, trend, kostnad och medelsjukperiod |
| `risk_reports.txt` | 10 strukturerade skyddsrondobservationer med sannolikhet/allvarlighet (1–5), kategori och ansvarig |

---

## Dataformat

### sick_leave_data.csv

```csv
avdelning,antal_anstallda,sjukskrivningsgrad,trend,vanligaste_orsak,kostnad_tkr,medelsjukperiod_dagar
Lager,45,22,4,Lyftskador,1980,18
Transport,30,28,6,Olyckor i trafik,1680,22
```

`trend` = förändring i procentenheter sedan förra perioden (positivt = försämring).

### risk_reports.txt

```
---OBSERVATION 1---
Plats: Gångzon, Produktionshall A
Beskrivning: Spillolja i gångzonen nära maskin 4.
Risk: Halkrisk – fallolycka med personskada.
Kategori: Olycksfall
Sannolikhet: 4
Allvarlighet: 4
Prioritet: HÖG
Ansvarig: Produktionschef
```

Fälten `Sannolikhet` och `Allvarlighet` (1–5) används för att rita riskmatrisen.

---

## Teknisk stack

- **Frontend:** [Streamlit](https://streamlit.io)
- **Visualisering:** [Plotly](https://plotly.com)
- **AI-motor:** [Ollama](https://ollama.com) (lokal LLM)
- **Modell:** `jobautomation/OpenEuroLLM-Swedish`
- **Språk:** Python 3.10+

---

## Projektstruktur

```
hackathon-arbetsliv/
├── app.py                  # Huvudapplikation
├── sick_leave_data.csv     # Exempeldata – sjukskrivningar
├── risk_reports.txt        # Exempeldata – skyddsrond
├── arbetslivAI.png         # Hero-bild
├── README.md               # Denna fil
└── .streamlit/
    └── config.toml         # Tema och serverinställningar
```

---

## Sekretess & säkerhet

- ✅ Ingen data lämnar din dator
- ✅ Ingen API-nyckel behövs
- ✅ Fungerar utan internetanslutning (efter att modellen laddats ner)
- ✅ Lämplig för känslig personaldata

---

*Byggt med ❤️ av Yoseph Berhane under Hackathon 2026 – Friskt & Säkert Arbetsliv*
