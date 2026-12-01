<div align="center">
  <img src="logo.png" alt="Card Shark Logo" width="300" />
</div>

# 🦈 Card Shark — Magic: The Gathering Deck Builder
**Team Delta Whale Sharks** · Kent State University (Software Engineering)

---

## 📌 Overview

**Card Shark** is a full-stack *Magic: The Gathering* web application for exploring the card catalog, tracking owned cards, learning game rules, and building legal decks through an interactive AI chat interface.

The system:
- Searches **35,884+ unique English Scryfall cards** stored in MongoDB
- Builds, critiques, and iteratively improves format-legal **60-card** and **100-card Commander** decks through a chat interface powered by **Kent State's Rocky LLM** and **LangChain**
- Estimates live USD deck costs with 1-click **TCGplayer Mass Entry** links
- Tracks private user accounts, saved decks with tags, and owned card collections

---

## ⚙️ Tech Stack

**Backend & AI**
- Python 3.10+
- MongoDB Atlas
- LangChain (`langchain-core`)
- Kent State Rocky API (`qwen3.8-27b`)
- Scryfall Bulk Data API
- `pymongo`, `bcrypt`, `requests`, `python-dotenv`, `ijson`

**Frontend**
- Streamlit (multi-page navigation, chat UI, custom dark theme in `.streamlit/config.toml`)

---

## 🎯 Project Objectives

- Browse and filter the full English Scryfall card catalog cleanly without duplicate printings
- Generate format-legal, popularity-ranked MTG decks from natural-language prompts
- Ground Rocky's deck critiques in real Scryfall rules text and feed critiques/lessons directly into improved deck rebuilds
- Provide live deck cost estimates and direct TCGplayer purchasing links
- Manage personal accounts, saved decks, and owned card collections with live ownership badges

---

## 🏗️ System Architecture

- **Data Source** → Scryfall Oracle Bulk API (`35,884+` English cards imported via `get_card_data.py`)
- **Database** → MongoDB Atlas (`Magic_Cards`: `Cards`, `decks`, `users`, `owned_cards`, `deck_lessons`)
- **AI Pipeline** → LangChain `RunnableLambda` + Rocky SSE Streaming (`_plan_searches` → `_execute_searches` → `_select_cards_with_llm` → `_cleanup_and_add_lands`)
- **Critique & Learning** → Grounded deck evaluation using real Scryfall oracle text, 1-click rebuild from critique, and cross-session lessons stored in `deck_lessons`
- **Frontend** → Multi-page Streamlit web app

---

## 🚀 Local Setup & Run

### 📋 Requirements
- Python 3.10+
- `pip`
- MongoDB Atlas cluster (or local MongoDB instance)
- Kent State `ROCKY_API_KEY` *(connect to campus Wi-Fi or the Kent State VPN if off-campus to reach `rocky.cs.kent.edu`)*

### 🔹 1. Clone Repository
```bash
git clone https://github.com/Cool22j/KentCS-SoftwareEngineering-DeltaWhaleSharks-Project.git
cd KentCS-SoftwareEngineering-DeltaWhaleSharks-Project
```

### 🔹 2. Create Virtual Environment

**🪟 Windows**
```powershell
python -m venv .venv
```

**🍎 Mac / Linux**
```bash
python3 -m venv .venv
```

### 🔹 3. Activate Virtual Environment

**🪟 Windows (PowerShell)**
```powershell
.\.venv\Scripts\Activate.ps1
```

**🍎 Mac / Linux**
```bash
source .venv/bin/activate
```

### 🔹 4. Install Dependencies
```bash
pip install -r requirements.txt
```

### 🔹 5. Create `.env` File
Create a `.env` file in the project root:

```env
MONGODB_URI=your_mongodb_connection_string
ROCKY_API_KEY=your_rocky_api_key
```

### 🔹 6. Import Cards from Scryfall
Populate `Magic_Cards.Cards` using the streaming Oracle bulk importer:

```bash
# Recommended: import the full ~35,884-card unique English catalog
python3 get_card_data.py

# Or import a quick 5,000-card sample for fast testing
python3 get_card_data.py --limit 5000
```

### 🔹 7. Run the App
```bash
streamlit run main.py
```

### 🌐 Access App
Once running, open your browser at:
```text
http://localhost:8501
```

---

## 🖥️ Deploying & Updating on Cassini

### 🔹 1. Connect to Cassini
```bash
ssh card_shark@cassini.cs.kent.edu
```

### 🔹 2. Update & Pull Latest Changes
1. Re-enter the existing `screen` session *(or create one with `screen -S cardshark`)*:
   ```bash
   screen -r cardshark
   ```
2. Stop the running app with **`Ctrl + C`**, then pull from `main`:
   ```bash
   cd ~/CardShark/KentCS-SoftwareEngineering-DeltaWhaleSharks-Project
   git pull origin main
   ```

### 🔹 3. Restart Card Shark
```bash
source .venv/bin/activate
streamlit run main.py --server.address 0.0.0.0 --server.port 8503
```
Detach from `screen` by pressing **`Ctrl + A`**, releasing both keys, then pressing **`D`**.

- **On campus / VPN:** `http://cassini.cs.kent.edu:8503`
- **Off-campus SSH tunnel (run on your local machine):** `ssh -N -L 8504:127.0.0.1:8503 card_shark@cassini.cs.kent.edu` → open `http://localhost:8504`

---

## 📁 Key Files

- `main.py` / `pages.py` — Entry point, session-cookie restore, and multi-page navigation
- `app.py` — Conversational Rocky Deck Builder, ground-checked deck critiques, 1-click critique rebuilds, and live Deck Canvas
- `recommendation.py` / `rocky.py` — 4-step LangChain deck pipeline, MongoDB filter validator, SSE client for Rocky, and `deck_lessons` memory
- `pricing.py` — Live Scryfall USD pricing calculator and TCGplayer Mass Entry URL generator
- `landing.py` / `search.py` — Home page and indexed pagination card search (`By Name` & `By Type`)
- `inventory.py` / `edit_deck.py` — Saved decks dashboard, card grid previews, tags, costs, and deck editor
- `collection.py` / `owned.py` — Personal card collection tracker and live `Owned ×N` badges
- `rules.py` — *Magic: The Gathering* rules reference and beginner's guide
- `login.py` / `users.py` / `user_database.py` — `bcrypt` user authentication and owner-scoped MongoDB CRUD
- `database.py` / `get_card_data.py` — MongoDB connection helpers and Scryfall Oracle bulk importer
- `.streamlit/config.toml` — Built-in Streamlit dark slate-navy theme & Google Fonts

---

## ✨ Future Improvements

- Option to build decks strictly from cards already in your **My Collection** inventory (`#42`)
- Visual mana-curve bar charts and type breakdown inside the Deck Canvas
- Dedicated Sideboard / Maybeboard support
- MTG Arena / Moxfield decklist text import
- Responsive mobile layout polish across wide card grids

---

## 👥 Team

**Delta Whale Sharks** — Kent State University

---

## 📌 Summary

**Card Shark** is a full-stack *Magic: The Gathering* platform that:
- Searches 35,884+ Scryfall cards cleanly and quickly
- Builds, critiques, and refines legal decks conversationally with Rocky
- Tracks costs, TCGplayer links, saved decks, and personal collections in one place
