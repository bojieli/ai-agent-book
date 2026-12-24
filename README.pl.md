# Agenci AI w głębi: zasady projektowania i praktyka inżynierska

[![PDF](https://img.shields.io/badge/PDF-pobierz-success.svg)](#-e-book) [![Czytaj online](https://img.shields.io/badge/🌐_Czytaj_online-bojieli.github.io-success?style=flat-square)](https://bojieli.github.io/ai-agent-book/astro/en/) [![Stars](https://img.shields.io/github/stars/bojieli/ai-agent-book?style=social)](https://github.com/bojieli/ai-agent-book) [![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE) [![Languages](https://img.shields.io/badge/tłumaczenia-16%20języków-informational.svg)](#-e-book)
[![Trending GitHub Project of the Day](https://img.shields.io/badge/GitHub%20Trending-Project%20of%20the%20Day-orange?logo=github)](https://github.com/trending)

**[中文](README.md) · [English](docs/en/README.md) · Polski ← bieżący · [Español](docs/es/README.md) · [Bahasa Indonesia](docs/id/README.md) · [العربية](docs/ar/README.md) · [繁體中文（台灣）](docs/zh-TW/README.md) · [Русский](docs/ru/README.md) · [Tiếng Việt](docs/vi/README.md) · [தமிழ்](docs/ta/README.md) · [日本語](docs/ja/README.md) · [Türkçe](docs/tr/README.md) · [한국어](docs/ko/README.md) · [Magyar](docs/hu/README.md) · [עברית](README.he.md) · [Português (Brasil)](README.ptbr.md) · [Монгол](book-mn/README.md)**

> Uwaga: polskie tłumaczenie wspomagane przez AI, podlega ludzkiemu przeglądowi technicznemu i językowemu. Wersja chińska jest źródłem normatywnym, angielska posłużyła jako referencja semantyczna.

[Edycja mongolska (rozdziały i źródło)](https://github.com/bojieli/ai-agent-book/blob/main/book-mn/README.md)

> 📥 **[Pobierz PDF / EPUB](#-e-book)** (zalecane) — edycje PDF / EPUB dają najlepszy komfort czytania; możesz też [czytać online](https://bojieli.github.io/ai-agent-book/astro/en/) (przełącznik języków, zwijane drzewo rozdziałów, podświetlenia i notatki, automatyczna przebudowa przy każdym pushu na main).

**Agent = LLM + kontekst + narzędzia** — książka rozwija tę formułę w 10 rozdziałach, prowadząc od zasad działania agentów AI do praktyki inżynierskiej. Pełny tekst, ilustracje i **93 towarzyszące eksperymenty** są otwarte. Zapraszamy do samodzielnego uruchamiania eksperymentów.

> 📚 **Książka siostrzana _AI Infra in Depth: Quantitative Analysis and System Design_ jest już otwarta** — czytaj na [github.com/bojieli/ai-infra-book](https://github.com/bojieli/ai-infra-book)
>
> Dobre aplikacje oparte na modelach wymagają też zrozumienia infrastruktury, na której działają. Książka siostrzana omawia AI Infra za treningiem i inferencją modeli: gdzie żyją parametry i stan kontekstu, jak wykonywane są obliczenia i jak współpracuje wiele akceleratorów.

> 📢 **Co zmieniło się w wersjach 2.0 i 3.0 (wobec 1.4):** wersje 2.0 i 3.0 łączą sekcję „interakcja asynchroniczna” z dawnego rozdziału 4 z materiałem o „agentach multimodalnych” z dawnego rozdziału 9 w nowy rozdział 6 „Interakcja: rozszerzanie przestrzeni obserwacji i akcji”. Dawne rozdziały 6 („Ewaluacja agentów”), 7 („Post-trening modelu”) i 8 („Ciągła ewolucja agentów”) przesunęły się o jeden i są teraz rozdziałami 7, 8 i 9.
>
> Jeśli czytasz starszy PDF, zalecamy [pobranie najnowszego](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-en.pdf). Nowe wydanie zawiera też wiele poprawek, więc korzystaj z najnowszej wersji.

| 📚 **10 rozdziałów** od podstaw do produkcji | 📂 **93** projekty towarzyszące (70+ samodzielnych) | 🌐 **15 języków**: CN / EN / ES / ID / AR / zh-TW / RU / TA / VI / JA / TR / KO / HU / HE / PT-BR |
| :---: | :---: | :---: |

## 📖 E-book

> 📥 **Pobierz** (zalecane; pełny tekst, za darmo i open source). Linki zawsze wskazują najnowszy build gałęzi `main`; stałe wydania są na stronie [Releases](https://github.com/bojieli/ai-agent-book/releases):
> - **Chiński (oryginał)**: [PDF](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-zh-CN.pdf) · [EPUB](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-zh-CN.epub)
> - **Angielski** (tłumaczenie społeczności, [@nsdevaraj](https://github.com/nsdevaraj) i [@whanyu1212](https://github.com/whanyu1212)): [PDF](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-en.pdf) · [EPUB](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-en.epub)
> - **Hiszpański** (tłumaczenie społeczności, [@santhreal](https://github.com/santhreal)): [PDF](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-es.pdf) · [EPUB](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-es.epub)
> - **Chiński tradycyjny (Tajwan)** (tłumaczenie społeczności, [@tigercosmos](https://github.com/tigercosmos)): [PDF](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-zh-TW.pdf) · [EPUB](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-zh-TW.epub)
> - **Rosyjski** (tłumaczenie społeczności, edycję utrzymuje [@ilkruglov](https://github.com/ilkruglov); podziękowania dla poprzedniego tłumacza [@ui99ru](https://github.com/ui99ru)): [PDF](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-ru.pdf) · [EPUB](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-ru.epub)
> - **Tamilski** (tłumaczenie społeczności, [@nsdevaraj](https://github.com/nsdevaraj)): [PDF](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-ta.pdf) · [EPUB](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-ta.epub)
> - **Wietnamski** (tłumaczenie społeczności, [@toanalien](https://github.com/toanalien)): [PDF](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-vi.pdf) · [EPUB](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-vi.epub)
> - **Japoński** (tłumaczenie społeczności, [@eltociear](https://github.com/eltociear)): [PDF](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-ja.pdf) · [EPUB](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-ja.epub)
> - **Arabski** (tłumaczenie społeczności, [@TheSyBuilder](https://github.com/TheSyBuilder)): [PDF](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-ar.pdf) · [EPUB](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-ar.epub)
> - **Turecki** (tłumaczenie społeczności, [@memisemre](https://github.com/memisemre)): [PDF](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-tr.pdf) · [EPUB](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-tr.epub)
> - **Koreański** (tłumaczenie społeczności, [@JeongJaeSoon](https://github.com/JeongJaeSoon)): [PDF](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-ko.pdf) · [EPUB](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-ko.epub)
> - **Mongolski** (tłumaczenie społeczności, [@ZERO1zx1](https://github.com/ZERO1zx1)): [PDF](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-mn.pdf) · [EPUB](https://github.com/bojieli/ai-agent-book/releases/download/latest/AI-Agents-in-Depth-mn.epub)
>
> 🌐 Możesz też [czytać online](https://bojieli.github.io/ai-agent-book/astro/en/) — przełącznik języków, zwijane drzewo rozdziałów, podświetlenia i notatki oraz bezpośrednie linki do eksperymentów. Automatyczna przebudowa przy każdym pushu na main.

Chińskie źródło tekstu jest w [`book/`](book/); wersje angielska, hiszpańska, arabska, chińska tradycyjna (Tajwan), rosyjska, tamilska, wietnamska, japońska, turecka i koreańska to wkład społeczności (mogą pozostawać w tyle za chińskim oryginałem) i leżą odpowiednio w [`book-en/`](book-en/), [`book-es/`](book-es/), [`book-ar/`](book-ar/), [`book-zhtw/`](book-zhtw/), [`book-ru/`](book-ru/), [`book-ta/`](book-ta/), [`book-vi/`](book-vi/), [`book-ja/`](book-ja/), [`book-tr/`](book-tr/), [`book-ko/`](book-ko/).

<details>
<summary><b>🔧 Zbudować PDF / EPUB samodzielnie?</b> (PDF wymaga pandoc / xelatex / ElegantBook)</summary>

- **EPUB**: użyj wspólnego buildera; zobacz [instrukcje budowy EPUB](EPUB.md)
- **Źródło tekstu**: `book/introduction.md` (wstęp), `book/chapter1.md` ~ `book/chapter10.md` (rozdziały 1–10), `book/afterword.md` (posłowie)
- **Budowa**: zainstaluj pandoc, xelatex, klasę ElegantBook i wymagane fonty, potem uruchom

  ```bash
  cd book && bash build_pdf.sh
  ```

  Rysunki są plikami SVG w `book/images/` i build używa ich bezpośrednio; szczegóły typografii w `book/preamble.tex` i `book/*.lua`.

</details>

## 📑 Przegląd treści (rozdziały 1–10)

Książka krąży wokół formuły **Agent = LLM + kontekst + narzędzia**, a dziesięć rozdziałów buduje ją stopniowo:

| Rozdz. | Temat | Podsumowanie w jednym zdaniu | Tekst | Kod |
| :--: | --- | --- | :--: | :--: |
| 1 | 🚀 **Podstawy agentów** | **Agent = LLM + kontekst + narzędzia**; inżynieria harnessu agenta to prawdziwa przewaga | [Czytaj](book-en/chapter1.md) | [4](chapter1/README.en.md) |
| 2 | 🎯 **Inżynieria kontekstu** | Kontekst ogranicza możliwości agenta: cache KV, inżynieria promptów, Agent Skills, kompresja kontekstu | [Czytaj](book-en/chapter2.md) | [9](chapter2/README.en.md) |
| 3 | 📚 **Pamięć użytkownika i bazy wiedzy** | Pamięć między sesjami i wiedza zewnętrzna: pamięć użytkownika, RAG, indeksy strukturalne, grafy wiedzy | [Czytaj](book-en/chapter3.md) | [12](chapter3/README.en.md) |
| 4 | 🛠️ **Narzędzia** | Narzędzia to ręce agenta: protokół MCP, narzędzia percepcji, wykonania i współpracy, agenci asynchroniczni sterowani zdarzeniami, proaktywne odkrywanie narzędzi | [Czytaj](book-en/chapter4.md) | [8](chapter4/README.en.md) |
| 5 | 💻 **Agent kodujący i generowanie kodu** | Kod to „narzędzie, które tworzy nowe narzędzia”; produkcyjny agent kodujący w całości | [Czytaj](book-en/chapter5.md) | [13](chapter5/README.en.md) |
| 6 | 🎙️ **Interakcja: rozszerzanie przestrzeni obserwacji i akcji** | Rozszerzanie przestrzeni obserwacji i akcji agenta w modalności i czasie: systemy asynchroniczne i zdarzeniowe, głos, Computer Use, robotyka | [Czytaj](book-en/chapter6.md) | [14](chapter6/README.en.md) |
| 7 | 🎯 **Ewaluacja agentów** | Zamiana wyników w porównywalne sygnały: środowiska ewaluacji, metryki, istotność statystyczna, selekcja sterowana ewaluacją | [Czytaj](book-en/chapter7.md) | [13](chapter7/README.en.md) |
| 8 | 🧠 **Post-trening modelu** | Trzy etapy: pre-trening, SFT i RL; kiedy wybrać SFT, a kiedy RL, internalizacja wywoływania narzędzi, efektywność próbek | [Czytaj](book-en/chapter8.md) | [19](chapter8/README.en.md) |
| 9 | 🔄 **Ciągła ewolucja agentów** | Sygnały uczenia z trajektorii wykonania i aktualizacja wiedzy, instrukcji, programów i parametrów | [Czytaj](book-en/chapter9.md) | [9](chapter9/README.en.md) |
| 10 | 🤝 **Współpraca wieloagentowa** | Inteligencja zbiorowa > indywidualna: ramy współpracy, współdzielenie i izolacja kontekstu, wyłaniające się „społeczeństwo agentów” | [Czytaj](book-en/chapter10.md) | [7](chapter10/README.en.md) |

> 💡 **Czytaj** = tekst rozdziału na GitHubie (markdown); **N** = liczba projektów towarzyszących, kliknij po kod. Typy projektów (✅ samodzielny / 📖 reprodukcja / 🚧 projekt) wyjaśnia README każdego rozdziału.
>
> 📚 Jak czytać tę książkę efektywnie? Zobacz **[Wskazówki do nauki](docs/en/LEARNING.md)** (kluczowe idee, ścieżka nauki, poziomy trudności, wskazówki praktyczne).

## 💻 Uruchamianie eksperymentów towarzyszących

Wspierany zakres to **Python 3.11–3.13**. Zależności instaluj według rozdziału z katalogu głównego repo; zamień `ch1` na `ch2`–`ch10` dla innego rozdziału:

```bash
# Zalecane: użyj zatwierdzonego uv.lock dla powtarzalnego środowiska rozdziału
uv sync --locked --extra ch1

# Bez uv: rozwiąż zależności z pyproject.toml przez pip
python -m pip install -e ".[ch1]"
```

Przed uruchomieniem eksperymentu wywołującego model postępuj według jego README w sprawie poświadczeń. Eksperymenty wspierające konfigurację z katalogu głównego mogą użyć `.env.example` skopiowanego do `.env` z co najmniej jednym kluczem providera; niektóre wymagają sąsiedniego `.env` albo wyeksportowanych zmiennych środowiskowych. Lokalnego Ollama z `--provider ollama` używaj tylko, gdy README lub CLI eksperymentu to wymienia.

Potem uruchom eksperyment z katalogu głównego repo, na przykład:

```bash
uv run python chapter1/context/main.py
# Po instalacji pip możesz też: python chapter1/context/main.py
```

- Zobacz [przewodnik instalacji uv](https://docs.astral.sh/uv/getting-started/installation/). `pip` jest nadal wspierany, ale rozwiązuje zależności na świeżo zamiast używać lockfile.
- Istniejące pliki `requirements.txt` na poziomie eksperymentu są nadal wspierane w trakcie migracji, zwłaszcza dla projektów izolowanych lub specjalnych ograniczeń wersji.
- `all` jest szerokie i przyjazne dla CPU, nie dosłownie każdy eksperyment. `uv sync` dokładnie synchronizuje bieżący wybór za każdym razem, więc łącz specjalne extras w jednym poleceniu, np. `uv sync --locked --extra ch2 --extra vllm` albo `uv sync --locked --extra ch7 --extra unsloth`; odpowiednik pip to `python -m pip install -e ".[ch2,vllm]"`.
- Postępuj według README każdego eksperymentu w sprawie zależności systemowych, takich jak przeglądarki, CUDA, FFmpeg, Ollama, przeglądarki Playwright i repozytoria zewnętrzne. Niektóre komponenty rozdziału 8 wymagają Pythona 3.12+.

## 🔑 Klucze API

Zalecamy wyrobienie kluczy API na kilku platformach dla wygody nauki. Zobacz [ten przewodnik](https://01.me/2025/07/llm-api-setup/) w sprawie wyboru modelu.

| Platforma | Link | Uwagi | Dostęp |
| --- | --- | --- | --- |
| **Kimi** (Moonshot) | <https://platform.moonshot.cn/> | Seria Kimi, mocna w długim kontekście i możliwościach agentowych | Chiny kontynentalne |
| **Zhipu GLM** | <https://open.bigmodel.cn/> | GLM-4.6 itd., mocny chiński, opłacalny | Chiny kontynentalne |
| **Siliconflow** | <https://siliconflow.cn/> | Różne modele open source (DeepSeek, Qwen itd.), szybki dostęp z Chin kontynentalnych | Chiny kontynentalne |
| **DeepSeek** | <https://platform.deepseek.com/> | Oficjalne API DeepSeek | Globalnie + Chiny kontynentalne |
| **API Route** | <https://www.api-route.com/> | Wiele modeli przez API zgodne z OpenAI; użyj `--provider api_route` i `API_ROUTE_API_KEY`, dokładne ID z [bieżącego katalogu](https://www.api-route.com/pricing) | Globalnie |
| **Atlas Cloud** | <https://www.atlascloud.ai/> | Modele wielu dostawców przez API zgodne z OpenAI | Globalnie |
| **Runcrate** | <https://runcrate.ai/> | Modele open-weight (DeepSeek, Qwen, GLM, Kimi itd.) przez API zgodne z OpenAI | Globalnie |
| **Opper** | <https://opper.ai/> | Gateway AI hostowane w UE, 700+ modeli od 50+ providerów za jednym API zgodnym z OpenAI | Globalnie |
| **MartLLM** | <https://martllm.com/> | Jeden klucz do modeli wielu dostawców (DeepSeek, Qwen, GPT, Claude, Gemini itd.) przez API zgodne z OpenAI, przedpłata pay-as-you-go | Globalnie |
| **Cheaper Inference** | <https://cheaperinference.com/> | Dostęp do GPT, Claude, Gemini, DeepSeek, GLM i innych przez API zgodne z OpenAI | Globalnie |
| **WorldRouter** | <https://www.worldrouter.ai/> | Jeden klucz do Claude, GPT, Gemini, DeepSeek, Kimi, GLM i innych przez API zgodne z OpenAI, pay as you go | Globalnie |
| **onomeo** | <https://onomeo.com/> | Jeden klucz do Claude, GPT, Gemini, DeepSeek i innych przez API zgodne z OpenAI, plus modele darmowe, pay as you go | Globalnie |
| **TeamoRouter** | <https://teamorouter.com/> | Jeden klucz do Claude, GPT, Gemini, DeepSeek, GLM, Kimi, Qwen i innych przez API zgodne z OpenAI, przedpłata pay-as-you-go; płatności kartą, WeChat Pay, Alipay lub USDT | Globalnie |
| **Straitly** | <https://straitly.ai/> | Jeden klucz API zgodny z OpenAI do 100+ modeli, w tym Claude, GPT, Gemini, Grok i DeepSeek, przedpłata za token, bez subskrypcji | Globalnie |
| **LLMTR** | <https://llmtr.com/> | Jeden klucz API zgodny z OpenAI do modeli wielu dostawców (Qwen, Mistral i inne), przedpłata za token | Globalnie |
| **Morse** | <https://trymorse.ai/inference> | Jeden klucz API zgodny z OpenAI do modeli open-weight (DeepSeek, GLM, Qwen, Kimi, Gemma i inne) | Globalnie |
| **Impact Relay** | <https://impact-relay.com/> | Jeden klucz do GPT, Claude, Gemini, Grok i innych przez API zgodne z OpenAI, plus modele darmowe, przedpłata za token | Globalnie |
| **TopxAI** | <https://api.topxai.xyz/> | Jeden klucz API zgodny z OpenAI do modeli TopxAI (topx-pip, topx-arc, topx-orb), przedpłata lub plan miesięczny | Globalnie |
| **Lunomi** | <https://lunomi.io/> | API zgodne z OpenAI do wariantów open-weight bez cenzury (DeepSeek V4.1 Flash, Qwen4 35B-A3B), przedpłata za token | Globalnie |
| **Krill AI** | [www.krill-code.com](https://www.krill-code.com/register?invite=Q8D3L35725) | Dostęp w jednym miejscu do głównych modeli globalnych i chińskich (OpenAI, Claude, Gemini, Grok, Kimi, GLM, DeepSeek, Qwen, Minimax) | Globalnie + Chiny kontynentalne |
| **OpenRouter** | <https://openrouter.ai/> | Dostęp w jednym miejscu do głównych modeli globalnych i chińskich (GPT, Claude, Gemini, Kimi, GLM, DeepSeek, Qwen itd.) | Globalnie |

## ❓ FAQ

**P: Czy jest PDF / EPUB? Muszę budować samodzielnie?**
Nie. Sekcja [E-book](#-e-book) zawiera linki do pobrania PDF / EPUB w 15 językach, zawsze wskazujące najnowszy build gałęzi `main`; możesz też [czytać online](https://bojieli.github.io/ai-agent-book/). Samodzielna budowa jest potrzebna tylko, gdy chcesz zmienić tekst i złożyć go od nowa.

**P: Jakiej wiedzy wstępnej potrzebuję?**
Sekcja „Wymagania wstępne” wstępu mówi to wprost: umiesz czytać i modyfikować umiarkowanie złożony kod Pythona; używałeś produktów LLM, takich jak ChatGPT lub Claude; znasz co najmniej jedno narzędzie AI do kodowania (Claude Code, Codex, Cursor itd.); znasz podstawy inżynierii oprogramowania, takie jak wiersz poleceń, Git, JSON i REST API. Poza rozdziałem 8 o post-treningu książka wymaga bardzo mało matematyki i uczenia maszynowego.

**P: Materiału jest dużo i szybko zapominam. Jak go przyswoić?**
Nie czytaj tylko tekstu. Zalecane podejście to praca praktyczna z eksperymentami każdego rozdziału — nie przez czytanie kodu towarzyszącego, lecz przez zrozumienie zasad projektowania z książki i ponowną implementację od zera z agentem kodującym, obserwowanie wyników i debugowanie tego, co nie działa zgodnie z oczekiwaniami; pytania do przemyślenia na końcu rozdziałów to też dobry autotest. Bardziej systematyczną ścieżkę znajdziesz we [Wskazówkach do nauki](docs/en/LEARNING.md). Jeden czytelnik ujął to dobrze: najpierw przeczytaj książkę cienko, potem grubo, potem znowu cienko.

**P: Czy muszę rozumieć kod eksperymentów linijka po linijce?**
Nie. Cały kod towarzyszący w tej książce wygenerowali agenci kodujący na podstawie manuskryptu i autor też nie czyta go linijka po linijce. Liczy się przemyślenie architektury, kluczowych komponentów i zasad projektowania, a potem pozwolenie AI napisać kod, uruchomić testy i naprawić błędy — człowiek odpowiada za projekt początkowy i końcową akceptację.

**P: Czy są odpowiedzi referencyjne do pytań do przemyślenia?**
Tak: [`book/reference-answers.md`](book/reference-answers.md) ([wersja online](https://bojieli.github.io/ai-agent-book/book/reference-answers/)). To referencje, nie jedyna słuszna odpowiedź; odmiennym zdaniem podziel się w Discussions.

**P: Jaki projekt praktyczny mogę zbudować po książce?**
Zalecamy zbudowanie od zera agenta kodującego jak Claude Code lub Codex: rozdziały 1–5 wystarczą na używalnego agenta kodującego; rozdziały 7 i 9 pomogą zbudować zestaw ewaluacji i poprawiać go na przypadkach błędów; rozdział 8 wchodzi w sam model; rozdziały 6 i 10 dodają tryby interakcji, takie jak głos i Computer Use, oraz współpracę wieloagentową. Od strony inżynierskiej — ewaluacja, obserwowalność, niezawodność — zacznij od eksperymentów ewaluacyjnych z rozdziału 7: najpierw zbuduj mały zestaw ewaluacji z kilkunastu zadań dla własnego agenta, potem iteruj na przypadkach błędów.

**P: Gdzie zadawać pytania i dyskutować?**
- Errata w tekście, błędy eksperymentów, problemy z tłumaczeniem: otwórz [Issue](https://github.com/bojieli/ai-agent-book/issues), podając rozdział, sekcję i oryginalne zdanie.
- Pytania o lekturę, dyskusje nad pytaniami do przemyślenia, dzielenie się doświadczeniem, rekomendacje zasobów: użyj [GitHub Discussions](https://github.com/bojieli/ai-agent-book/discussions).

**P: Znalazłem błąd i chcę go poprawić. Co robić?**
Pull Requesty są mile widziane. Edycja chińska w [`book/`](book/) jest źródłem prawdy, a inne języki synchronizuje się z niej: zmieniając tekst, edytuj tylko wersję chińską i zaznacz to w PR; tłumaczenia synchronizuje się razem po merge. Szczegóły w sekcji [Współpraca](#-współpraca).

## 💎 Sponsorzy

Dziękujemy **Krill AI** za sponsorowanie projektu! Krill zapewnia oficjalny, stabilny i ultraszybki relay API dla GPT / Claude / Gemini i wielu modeli chińskich, z dostosowaniem enterprise, fakturowaniem i dedykowanym wsparciem technicznym 7×16 h oraz wyłącznie zaadaptowanym połączeniem WebSocket dla błyskawicznego czasu do pierwszego tokenu.

Krill ma specjalną ofertę dla czytelników książki: zarejestruj się przez [ten link](https://www.krill-code.com/register?invite=Q8D3L35725) i przy doładowaniu wpisz kod promocyjny „ai-agent-book”, aby dostać 23% zniżki na pierwszy plan Codex!

> 🧪 Status wykonania eksperymentów, dowody i otwarte bramki śledzi osobno [`EXPERIMENT_STATUS.md`](docs/EXPERIMENT_STATUS.md); sklonowanie lub instalacja kodu źródłowego nie ustanawia ukończenia.

## 📦 Dodatek · Pozyskiwanie repozytoriów zewnętrznych

23 repozytoria zewnętrzne dla benchmarków, frameworków treningowych i platform robotycznych z rozdziałów 6, 7, 9, 10 **nie są dołączone** (rozmiar i licencje) i trzeba je sklonować do odpowiednich katalogów.

### Skrypt klonowania jednym poleceniem

<details>
<summary><b>🔧 Rozwiń polecenia klonowania</b> (23 repozytoria zewnętrzne)</summary>

```bash
# Chapter 6 · Evaluation Benchmarks
git clone https://github.com/google-research/android_world.git         chapter6/android_world
git clone https://huggingface.co/datasets/gaia-benchmark/GAIA          chapter6/GAIA
git clone https://github.com/xlang-ai/OSWorld.git                      chapter6/OSWorld
git clone https://github.com/SWE-bench/SWE-bench.git                   chapter6/SWE-bench
git clone https://github.com/sierra-research/tau2-bench.git            chapter6/tau2-bench
git clone https://github.com/laude-institute/terminal-bench.git        chapter6/terminal-bench

# Chapter 7 · Training Frameworks (bojieli/* are book-adapted forks)
git clone https://github.com/bojieli/minimind.git                      chapter7/MiniMind-pretrain/minimind      # Exp 7-3 train LLM from scratch
git clone https://github.com/bojieli/minimind-v.git                    chapter7/MiniMind-pretrain/minimind-v    # Exp 7-4 train VLM from scratch (projection layer)
git clone https://github.com/bojieli/AdaptThink.git                    chapter7/AdaptThink-original
git clone https://github.com/bojieli/AWorld.git                        chapter7/AWorld
git clone https://github.com/bojieli/SFTvsRL.git                       chapter7/SFTvsRL
git clone https://github.com/bojieli/verl.git                          chapter7/verl
git clone https://github.com/bojieli/SandboxFusion.git chapter7/SandboxFusion && git -C chapter7/SandboxFusion fetch origin 4a0d573ebd64c98234c190a9d1d49e4276199a0c && git -C chapter7/SandboxFusion checkout --detach 4a0d573ebd64c98234c190a9d1d49e4276199a0c && test "$(git -C chapter7/SandboxFusion rev-parse HEAD)" = "4a0d573ebd64c98234c190a9d1d49e4276199a0c"  # Exp 7-15 code sandbox
git clone https://github.com/thinking-machines-lab/tinker-cookbook.git chapter7/tinker-cookbook
git clone https://github.com/19PINE-AI/rlvp.git                        chapter7/RLVP/rlvp                       # Exp 7-14 RLVP paper code
git clone https://github.com/PRIME-RL/SimpleVLA-RL.git                 chapter7/SimpleVLA-RL/SimpleVLA-RL       # Exp 7-13 vision-language-action RL

# Chapter 9 · Browser Automation & Claude Examples
git clone https://github.com/browser-use/browser-use.git               chapter9/browser-use
git clone https://github.com/anthropics/claude-quickstarts.git         chapter9/claude-quickstarts
git clone https://github.com/Vector-Wangel/XLeRobot.git chapter9/XLeRobot && git -C chapter9/XLeRobot fetch origin 3d14695e40c9c68229c0aacffca6053c75cd3eb6 && git -C chapter9/XLeRobot checkout --detach 3d14695e40c9c68229c0aacffca6053c75cd3eb6 && test "$(git -C chapter9/XLeRobot rev-parse HEAD)" = "3d14695e40c9c68229c0aacffca6053c75cd3eb6"  # Exp 9-7/9-9 shared
git clone https://github.com/Grigorij-Dudnik/RoboCrew.git chapter9/RoboCrew && git -C chapter9/RoboCrew fetch origin c749148f29bd14e61347f9fc3530c343fff0d994 && git -C chapter9/RoboCrew checkout --detach c749148f29bd14e61347f9fc3530c343fff0d994 && test "$(git -C chapter9/RoboCrew rev-parse HEAD)" = "c749148f29bd14e61347f9fc3530c343fff0d994"  # Exp 9-8/9-9; RoboCrew v0.3.1
git clone https://github.com/StoneT2000/lerobot-sim2real.git chapter9/lerobot-sim2real && git -C chapter9/lerobot-sim2real fetch origin 87d6c1d969f6e0ca4dc5697940804e231118a63a && git -C chapter9/lerobot-sim2real checkout --detach 87d6c1d969f6e0ca4dc5697940804e231118a63a && test "$(git -C chapter9/lerobot-sim2real rev-parse HEAD)" = "87d6c1d969f6e0ca4dc5697940804e231118a63a"  # Exp 9-11

# Chapter 10 · Dual-Agent Architecture (now independent TalkAct project) + Stanford AI Town
git clone https://github.com/19PINE-AI/TalkAct.git                     chapter10/use-computer-while-calling
git clone https://github.com/joonspk-research/generative_agents.git    chapter10/generative_agents             # Exp 10-5 Stanford AI Town
```

> If a project README specifies a particular commit, `git checkout` to that version for reproducibility. Chapter 10's `use-computer-while-calling` has evolved into the independently maintained [19PINE-AI/TalkAct](https://github.com/19PINE-AI/TalkAct); this repo does not bundle that directory — use the clone command above to fetch it.


> Jeśli README projektu wskazuje konkretny commit, wykonaj `git checkout` do tej wersji dla powtarzalności. `use-computer-while-calling` z rozdziału 10 ewoluowało w niezależnie utrzymywany [19PINE-AI/TalkAct](https://github.com/19PINE-AI/TalkAct); to repo nie dołącza tego katalogu — użyj polecenia klonowania powyżej.

</details>

## 🤝 Współpraca

Książka i kod towarzyszący są w pełni open source. Pull Requesty są bardzo mile widziane:

| Typ | Uwagi |
| --- | --- |
| 📝 **Treść książki** | Errata, uzupełnienia, jaśniejsze sformułowania lub nowe osiągnięcia (tekst w `book/chapter*.md`) |
| 🐛 **Ulepszenia kodu i poprawki błędów** | Uczyń projekty towarzyszące solidniejszymi, użyteczniejszymi i gotowymi do produkcji |
| 🧪 **Nowe projekty praktyczne** | Dodaj lub zastąp lepszymi implementacjami eksperymentów albo wnios nowe przykłady |
| 🎨 **Projekt rysunków** | Bezpośrednio poprawiaj wykresy SVG w `book/images/` |
| 🌐 **Nowe tłumaczenia** | Tłumaczenia na kolejne języki są mile widziane; jako referencję zobacz angielski (`book-en/`), arabski (`book-ar/`), chiński tradycyjny/Tajwan (`book-zhtw/`), rosyjski (`book-ru/`), tamilski (`book-ta/`), wietnamski (`book-vi/`), japoński (`book-ja/`), turecki (`book-tr/`) i koreański (`book-ko/`) |

Przed wysłaniem uruchom odpowiednie eksperymenty, aby potwierdzić powtarzalność; pomysły możesz najpierw przedyskutować w issue.

## 📄 Licencja

Projekt jest objęty licencją [Apache License 2.0](LICENSE). Szczegóły w pliku [`LICENSE`](LICENSE). Niektóre podprojekty mogą zawierać własne informacje licencyjne; sprawdź podprojekt.

## ⭐ Historia gwiazdek

<a href="https://star-history.com/#bojieli/ai-agent-book&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/star-history-dark.png" />
    <source media="(prefers-color-scheme: light)" srcset="assets/star-history-light.png" />
    <img alt="Wykres historii gwiazdek" src="assets/star-history-light.png" width="100%" />
  </picture>
</a>

<sub>Generowane przez [`scripts/gen_star_history.py`](scripts/gen_star_history.py), aktualizowane codziennie przez [GitHub Actions](.github/workflows/star-history.yml) · Kliknij obraz po dane na żywo</sub>
