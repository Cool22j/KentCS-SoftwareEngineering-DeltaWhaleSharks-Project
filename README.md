<div align="center">
  <img src="logo.png" alt="Card Shark Logo" width="340" />

  <h3>AI-Powered <i>Magic: The Gathering</i> Deck Builder &amp; Collection Manager</h3>

  <p>
    <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/Streamlit-App-FF4B4B?logo=streamlit&logoColor=white" alt="Streamlit" />
    <img src="https://img.shields.io/badge/MongoDB-Atlas%20%2F%20Local-47A248?logo=mongodb&logoColor=white" alt="MongoDB" />
    <img src="https://img.shields.io/badge/LangChain-LCEL%20Pipeline-1C3C3C" alt="LangChain" />
    <img src="https://img.shields.io/badge/LLM-Kent%20State%20Rocky-002664" alt="Rocky LLM" />
  </p>
</div>

---

**Card Shark** is a full-stack web application built by Team **Delta Whale Sharks** (Kent State University — Software Engineering) that helps *Magic: The Gathering* players search the Scryfall card catalog, track the cards they own, learn the rules of the game, and build format-legal 60-card and 100-card Commander decks through a conversational AI interface powered by **Rocky** and **LangChain**.

---

## ✨ Features

| Page | What You Can Do |
| :--- | :--- |
| **🏠 Home & Card Search** (`landing.py`, `search.py`) | Browse and search English *Magic: The Gathering* cards with filters for card type, colors, mana value, rarity, and set, complete with high-resolution Scryfall card art. |
| **🤖 AI Deck Builder** (`app.py`, `recommendation.py`) | Chat with Rocky to generate a complete, format-legal deck from a strategy or vibe, send follow-up messages to refine it, adjust card quantities (`−` / `+` / `✕`), add cards by name, and export `.txt` decklists (MTGO / Arena style). |
| **🗂️ Deck Inventory & Editor** (`inventory.py`, `edit_deck.py`) | Save decks to your account, organize them with custom tags, view visual card previews, and reopen any deck to add, swap, or remove cards. |
| **📚 My Collection** (`collection.py`, `owned.py`) | Log the physical cards and printings you own. Live ownership badges (`Owned ×4`, `Own 2 of 4`) automatically appear across Card Search, Deck Builder, and Deck Inventory. |
| **📖 Rules & Beginner's Guide** (`rules.py`) | Step-by-step guide covering turn structure, card types, the five colors of Magic, evergreen keywords, and deck-building fundamentals for new players. |
| **👤 Accounts** (`login.py`, `users.py`) | Register and sign in with `bcrypt`-hashed passwords and persistent cookie-backed sessions so your decks and collection stay private to your account. |

---

## 🚀 Getting Started (Run Locally)

### 1. Prerequisites
- **Python 3.10+**
- **MongoDB** (a [MongoDB Atlas](https://www.mongodb.com/atlas) cluster or local MongoDB server)
- **Kent State Rocky API Key** (`ROCKY_API_KEY`) — *Note: if you are off-campus, connect to the Kent State VPN if required to reach `rocky.cs.kent.edu`.*

### 2. Install Dependencies
Clone the repository, create a virtual environment, and install the required packages:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python3 -m pip install -r requirements.txt
```

### 3. Configure Your `.env` File
Create a `.env` file in the root directory of the project:

```env
MONGODB_URI="mongodb+srv://<username>:<password>@<cluster>.mongodb.net/"
ROCKY_API_KEY="sk_..."
```

### 4. Import Cards from Scryfall
Populate your MongoDB `Magic_Cards.Cards` collection using the Scryfall bulk importer:

```bash
# Quick start: import a 5,000-card English sample
python3 get_card_data.py --limit 5000

# Recommended for full deck-building coverage: import the entire English Scryfall catalog
python3 get_card_data.py
```

### 5. Launch Card Shark
```bash
streamlit run main.py
```
Open the local URL shown in your terminal (typically `http://localhost:8501`).

---

## 💡 Using the Conversational Deck Builder

1. Open **Deck Builder** in the top navigation bar.
2. *(Optional)* Enter a **Deck Name**, **Colors** (accepts guild/shard names like `Dimir` or `Grixis`, color words like `blue-black`, or mana symbols like `U B` — leave blank to let Card Shark infer colors automatically), and choose your **Format** (`Standard`, `Modern`, `Commander`, `Pioneer`, `Legacy`, `Vintage`, or `Pauper`).
3. Type what kind of deck you want in the chat box at the bottom! Examples:
   - *"A fast mono-red burn deck with cheap damage instants and creatures that trigger when I cast spells"*
   - *"Creatures that gain life whenever another creature enters and payoffs that drain the opponent when I gain life"*
   - *"Make a Commander deck built around sacrificing creatures for value and drawing cards"*
4. **Refine via Chat:** Send follow-up messages in the chat (e.g., *"Add more counterspells and board wipes"*) to adjust the strategy and regenerate the decklist on the right.
5. **Customize & Save:** Tweak individual copies with `+` / `−`, add specific cards with the inline **Add** bar, click **Save** (when logged in) to store it in your **Deck Inventory**, or click **Export** to download a `.txt` list.

---

## 🧠 How the LangChain + Rocky Pipeline Works

```mermaid
flowchart LR
    A["User Chat Prompt"] --> B["1. _plan_searches\n(Colors & Sub-Goals)"]
    B --> C["2. _execute_searches\n(Rocky JSON -> MongoDB)"]
    C --> D["3. _select_cards_with_llm\n(Rocky Picks Core Cards)"]
    D --> E["4. _cleanup_and_add_lands\n(Legality, Copies & Mana Base)"]
    E --> F["Finished 60 / 100-Card Deck"]
```

When you submit a message in `app.py`, `recommendation.py` runs a four-step **LangChain `RunnableLambda`** pipeline backed by `rocky.py` (`ChatPromptTemplate | RunnableLambda | JsonOutputParser` streaming over SSE from `https://rocky.cs.kent.edu/v1/responses`):

1. **Plan Searches (`_plan_searches`):** Infers the deck's color identity (if left blank) using MTG color-pie heuristics and splits the user's prompt into focused sub-search goals.
2. **Generate & Run MongoDB Queries (`_execute_searches`):** For each sub-goal, Rocky outputs structured JSON:
   ```json
   {
     "query": "Searching for cards that counter spells or bounce permanents",
     "output": { "oracle_text": { "$regex": "counter target|return target", "$options": "i" } }
   }
   ```
   Python validates the generated filter against an allowlist of safe fields/operators (`validate_filter`), enforces English format legality and color identity (`build_base_filter`), queries MongoDB, and ranks results by Scryfall popularity (`edhrec_rank` & `penny_rank`).
3. **Select Core Cards (`_select_cards_with_llm`):** Interleaves results from all sub-searches and sends the top popularity-ranked candidates to Rocky, which selects the best-fitting synergy cards, quantities, roles, and strategy explanation.
4. **Deterministic Cleanup & Mana Base (`_cleanup_and_add_lands`):** Verifies every card against the retrieved pool (including double-faced `//` cards), enforces format copy limits (`4` copies in 60-card formats, `1` copy in Commander), tops up any remaining spell slots from ranked candidates, and calculates Basic Lands proportional to colored mana pips in your spells.

---

## 📁 Project Overview

| File | Purpose |
| :--- | :--- |
| `main.py` | App entry point, session-cookie restoration, logo, and top navigation bar |
| `pages.py` | `st.Page` route definitions for multi-page navigation |
| `landing.py` | Home page with hero branding, card search, and quick links |
| `app.py` | Conversational AI Deck Builder & interactive side-by-side Deck Panel |
| `recommendation.py` | 4-step LangChain `RunnableLambda` deck-building pipeline & MongoDB filter validator |
| `rocky.py` | LangChain client & SSE stream handler for Kent State's Rocky LLM API |
| `search.py` | Reusable Scryfall card search UI, filters, and detail modals |
| `inventory.py` | Saved user decks grid with previews, tags, and ownership counts |
| `edit_deck.py` | Dedicated editor for modifying saved decks, cards, and tags |
| `collection.py` | Personal card collection tracker by set printing and quantity |
| `owned.py` | Shared helpers for rendering owned-card badges and deck ownership totals |
| `rules.py` / `beginner.py` | *Magic: The Gathering* rules reference and new-player guide |
| `login.py` / `users.py` | User registration, `bcrypt` authentication, and account management |
| `database.py` | Shared MongoDB connection (`Magic_Cards`) and Scryfall catalog queries |
| `user_database.py` | Owner-scoped CRUD operations for users, sessions, saved decks, and owned cards |
| `get_card_data.py` | Streaming Scryfall bulk-data importer and MongoDB index initializer |

---

## 🖥️ Deploying & Updating on Cassini

Whenever new changes are merged or pushed to the GitHub `main` branch, update the live Kent State **Cassini** server with the steps below:

### 1. Connect to Cassini via SSH
Connect in VS Code (*Remote - SSH*) or from your terminal (just like `wasp` / `hornet`):
```bash
ssh card_shark@cassini.cs.kent.edu
```

### 2. Pull the Latest Changes
1. Re-enter the existing `screen` session *(or run `screen -S cardshark` if none is running yet)*:
   ```bash
   screen -r cardshark
   ```
2. Stop the currently running Streamlit server with **`Ctrl + C`**.
3. Pull the latest commits from `main`:
   ```bash
   cd ~/CardShark/KentCS-SoftwareEngineering-DeltaWhaleSharks-Project
   git pull origin main
   ```

### 3. Restart Card Shark
1. Activate the virtual environment *(and sync packages if `requirements.txt` changed)*:
   ```bash
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Launch the Streamlit server on port `8503`:
   ```bash
   streamlit run main.py --server.address 0.0.0.0 --server.port 8503
   ```
3. **Detach from `screen`** so the app keeps running in the background: press **`Ctrl + A`**, release both keys, then press **`D`**.

---

## 🛠️ Troubleshooting

- **"No matching cards found in the database":** Make sure you ran `python3 get_card_data.py` first. If you imported a small `--limit` sample, re-run `python3 get_card_data.py` without `--limit` so all colors and formats have full card pools.
- **`MONGODB_URI is not set` or timeout:** Check that `.env` exists in the project root, your connection string is valid, and your IP address is allowlisted in MongoDB Atlas (*Network Access*).
- **`ROCKY_API_KEY is not set` or connection error to `rocky.cs.kent.edu`:** Verify `ROCKY_API_KEY` is in `.env` and that you are on the Kent State network or connected to the Kent State VPN.
