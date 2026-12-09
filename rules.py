import html
import streamlit as st

IS_LIGHT = st.context.theme.type == "light"

if IS_LIGHT:
    _THEME = {
        "hero_bg": "linear-gradient(135deg, rgba(255, 247, 237, 0.96), rgba(255, 237, 213, 0.94))",
        "hero_border": "rgba(194, 65, 12, 0.28)",
        "card_bg": "rgba(255, 248, 240, 0.93)",
        "card_border": "rgba(124, 45, 18, 0.18)",
        "title": "#7C2D12",
        "text": "#431407",
        "muted": "#7C2D12",
        "accent": "#C2410C",
        "pill_bg": "rgba(194, 65, 12, 0.10)",
        "pill_border": "rgba(194, 65, 12, 0.25)",
        "stack_top_bg": "rgba(194, 65, 12, 0.12)",
        "stack_bot_bg": "rgba(124, 45, 18, 0.06)",
    }
else:
    _THEME = {
        "hero_bg": "linear-gradient(135deg, #141D33 0%, #1E293B 100%)",
        "hero_border": "rgba(56, 189, 248, 0.35)",
        "card_bg": "rgba(20, 29, 51, 0.85)",
        "card_border": "rgba(56, 189, 248, 0.20)",
        "title": "#F8FAFC",
        "text": "#CBD5E1",
        "muted": "#94A3B8",
        "accent": "#38BDF8",
        "pill_bg": "rgba(56, 189, 248, 0.14)",
        "pill_border": "rgba(56, 189, 248, 0.35)",
        "stack_top_bg": "rgba(56, 189, 248, 0.15)",
        "stack_bot_bg": "rgba(148, 163, 184, 0.08)",
    }

st.markdown(
    f"""
    <style>
    .rules-hero {{
        background: {_THEME['hero_bg']};
        border: 1px solid {_THEME['hero_border']};
        border-left: 5px solid {_THEME['accent']};
        border-radius: 16px;
        padding: 26px 28px;
        margin-bottom: 18px;
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.14);
    }}
    .rules-hero h1 {{
        color: {_THEME['title']} !important;
        text-shadow: none !important;
        margin: 0 0 8px 0 !important;
        font-size: 2rem !important;
        line-height: 1.2 !important;
    }}
    .rules-hero p {{
        color: {_THEME['text']};
        font-size: 15.5px;
        margin: 0 0 14px 0;
        line-height: 1.5;
    }}
    .rules-pills {{
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
    }}
    .rules-pill {{
        display: inline-block;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
        background: {_THEME['pill_bg']};
        color: {_THEME['accent']};
        border: 1px solid {_THEME['pill_border']};
    }}
    .rules-card {{
        background: {_THEME['card_bg']};
        border: 1px solid {_THEME['card_border']};
        border-radius: 14px;
        padding: 18px 20px;
        margin-bottom: 14px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.08);
    }}
    .rules-card-head {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        margin-bottom: 8px;
    }}
    .rules-card-title {{
        color: {_THEME['title']};
        font-size: 17px;
        font-weight: 700;
        margin: 0;
    }}
    .rules-card-tag {{
        font-size: 11px;
        font-weight: 600;
        padding: 2px 9px;
        border-radius: 999px;
        background: {_THEME['pill_bg']};
        color: {_THEME['accent']};
        border: 1px solid {_THEME['pill_border']};
        white-space: nowrap;
    }}
    .rules-card p, .rules-card li {{
        color: {_THEME['text']};
        font-size: 14px;
        line-height: 1.55;
    }}
    .rules-card ul {{
        margin: 6px 0 0 0;
        padding-left: 18px;
    }}
    .rules-card li {{
        margin-bottom: 4px;
    }}
    .rules-mana-card {{
        background: {_THEME['card_bg']};
        border: 1px solid {_THEME['card_border']};
        border-radius: 14px;
        padding: 16px 15px;
        height: 100%;
        min-height: 155px;
    }}
    .rules-mana-title {{
        color: {_THEME['title']};
        font-size: 16px;
        font-weight: 700;
        margin: 0 0 6px 0;
        display: flex;
        align-items: center;
        gap: 8px;
    }}
    .rules-mana-dot {{
        width: 12px;
        height: 12px;
        border-radius: 50%;
        display: inline-block;
        flex-shrink: 0;
    }}
    .rules-mana-body {{
        color: {_THEME['text']};
        font-size: 13.5px;
        line-height: 1.5;
        margin: 0;
    }}
    .rules-stack-box {{
        background: {_THEME['card_bg']};
        border: 1px solid {_THEME['card_border']};
        border-radius: 14px;
        padding: 18px 20px;
    }}
    .rules-stack-item {{
        border-radius: 10px;
        padding: 12px 14px;
        margin-bottom: 10px;
        color: {_THEME['text']};
        font-size: 13.5px;
        line-height: 1.45;
    }}
    .rules-stack-top {{
        background: {_THEME['stack_top_bg']};
        border-left: 4px solid {_THEME['accent']};
    }}
    .rules-stack-bot {{
        background: {_THEME['stack_bot_bg']};
        border-left: 4px solid {_THEME['muted']};
    }}
    .rules-cta {{
        background: {_THEME['hero_bg']};
        border: 1px solid {_THEME['hero_border']};
        border-radius: 16px;
        padding: 22px 26px;
        text-align: center;
        margin-top: 12px;
        margin-bottom: 14px;
    }}
    .rules-cta h3 {{
        color: {_THEME['title']} !important;
        text-shadow: none !important;
        margin: 0 0 6px 0 !important;
    }}
    .rules-cta p {{
        color: {_THEME['text']};
        margin: 0;
        font-size: 14.5px;
    }}
    </style>
    <div class="rules-hero">
        <h1>Magic: The Gathering Rules &amp; Beginner's Guide</h1>
        <p>
            A complete reference for turn structure, combat, the stack, card types, formats,
            creature keywords, and building your first deck.
        </p>
        <div class="rules-pills">
            <span class="rules-pill">5 Turn Phases</span>
            <span class="rules-pill">Combat &amp; The Stack</span>
            <span class="rules-pill">Color Pie &amp; Card Types</span>
            <span class="rules-pill">Format Limits</span>
            <span class="rules-pill">Keywords &amp; Glossary</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


def _render_card(title, bullets_or_html, tag="", is_list=True):
    """Render a themed rules card with an optional right-aligned badge."""
    tag_html = f"<span class='rules-card-tag'>{html.escape(tag)}</span>" if tag else ""
    if is_list:
        items_html = "".join(f"<li>{item}</li>" for item in bullets_or_html)
        body_html = f"<ul>{items_html}</ul>"
    else:
        body_html = f"<p style='margin:0;'>{bullets_or_html}</p>"
    st.markdown(
        f"""
        <div class="rules-card">
            <div class="rules-card-head">
                <div class="rules-card-title">{html.escape(title)}</div>
                {tag_html}
            </div>
            {body_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


tab_turn, tab_stack, tab_cards, tab_formats, tab_keywords, tab_deck = st.tabs([
    "Turn & Combat",
    "Stack & Priority",
    "Cards & Mana",
    "Formats",
    "Keywords & Playstyles",
    "Deck Building & Terms",
])


# -------------------------------------------------------------
# TAB 1: TURN PHASES, SETUP, COMBAT & WIN CONDITIONS
# -------------------------------------------------------------
with tab_turn:
    col_left, col_right = st.columns(2, gap="large")

    with col_left:
        st.subheader("The Five Phases of a Turn")
        st.caption("Every turn proceeds through these five phases in strict order.")

        _render_card(
            "1. Beginning Phase",
            [
                "<strong>Untap Step:</strong> Untap all your tapped permanents (Lands, Creatures, Artifacts). Neither player gets priority here.",
                "<strong>Upkeep Step:</strong> <em>\"At the beginning of your upkeep\"</em> triggers go on the stack. Players may cast Instants and activate abilities.",
                "<strong>Draw Step:</strong> Draw the top card of your library. (In 1v1, the player going first skips their turn-1 draw step.)",
            ],
            tag="Untap · Upkeep · Draw",
        )
        _render_card(
            "2. Pre-Combat Main Phase",
            [
                "Play <strong>one Land</strong> per turn (lands do not use the stack and cannot be countered).",
                "Cast Sorceries, Creatures, Artifacts, Enchantments, Planeswalkers, and Instants.",
                "Activate permanent abilities.",
            ],
            tag="Sorcery Speed",
        )
        _render_card(
            "3. Combat Phase",
            [
                "Attack opponents or planeswalkers with untapped creatures that do not have summoning sickness.",
                "Moves through 5 sub-steps: Beginning of Combat, Declare Attackers, Declare Blockers, Combat Damage, and End of Combat.",
            ],
            tag="5 Sub-Steps",
        )
        _render_card(
            "4. Post-Combat Main Phase",
            [
                "Identical rules to the first main phase.",
                "Play your land for the turn here if you didn't play one pre-combat.",
                "Great window to commit new creatures or sorceries after seeing how combat resolved.",
            ],
            tag="Sorcery Speed",
        )
        _render_card(
            "5. Ending Phase",
            [
                "<strong>End Step:</strong> <em>\"At the beginning of the end step\"</em> triggers resolve; final window for Instants.",
                "<strong>Cleanup Step:</strong> Discard down to max hand size (usually 7), clear marked damage, and end <em>\"until end of turn\"</em> effects.",
            ],
            tag="End · Cleanup",
        )

    with col_right:
        st.subheader("Combat Step-by-Step")
        st.caption("Expand each step for priority and damage rules.")

        combat_steps = [
            (
                "Step 1: Beginning of Combat",
                "Active player announces entry into combat. Opponents get priority to cast instants or tap down attackers before they are declared.",
            ),
            (
                "Step 2: Declare Attackers",
                "Active player chooses which untapped creatures attack and whom they attack, tapping them (unless they have Vigilance). Priority passes afterward.",
            ),
            (
                "Step 3: Declare Blockers",
                "Defending player assigns untapped creatures to block attackers. Multiple creatures may block one attacker; the attacker orders blockers for damage.",
            ),
            (
                "Step 4: Combat Damage",
                "Creatures deal damage equal to their Power. First Strike / Double Strike creatures create an earlier damage step. Lethal damage destroys creatures immediately.",
            ),
            (
                "Step 5: End of Combat",
                "<em>\"At end of combat\"</em> triggers resolve. Surviving creatures remain on the battlefield and play moves to the Post-Combat Main Phase.",
            ),
        ]
        for step_title, step_desc in combat_steps:
            with st.expander(step_title, expanded=False):
                st.markdown(step_desc, unsafe_allow_html=True)

        st.subheader("Starting the Game & Mulligans")
        _render_card(
            "Opening Hand & Mulligans",
            [
                "<strong>Shuffle & Draw 7:</strong> Mix your library and draw seven cards.",
                "<strong>Mulligan:</strong> If you dislike your hand, shuffle it back and draw 7 new cards—then put 1 card on the bottom of your library for each mulligan taken.",
                "<strong>Begin Play:</strong> Once all players keep, turn 1 begins.",
            ],
            tag="Setup",
        )

        st.subheader("How to Win the Game")
        _render_card(
            "Four Ways to Win",
            [
                "<strong>Zero Life:</strong> Reduce your opponent's life total (usually 20, or 40 in Commander) to 0 or less via combat or damage spells.",
                "<strong>Empty Library (Mill):</strong> If an opponent must draw from an empty library, they lose.",
                "<strong>10 Poison Counters:</strong> A player with 10 or more poison counters loses immediately.",
                "<strong>Special Card Effects:</strong> Some cards state alternate win conditions—read them carefully.",
            ],
            tag="Win Conditions",
        )


# -------------------------------------------------------------
# TAB 2: THE STACK & PRIORITY
# -------------------------------------------------------------
with tab_stack:
    s_left, s_right = st.columns([1.15, 1], gap="large")

    with s_left:
        st.subheader("The Stack: Last In, First Out (LIFO)")
        _render_card(
            "How Spells & Abilities Resolve",
            [
                "<strong>1. Casting a Spell:</strong> Placing a spell or activated ability onto the stack and paying its mana costs immediately.",
                "<strong>2. Passing Priority:</strong> Before anything resolves, priority passes to opponents so they can respond with Instants or activated abilities.",
                "<strong>3. Top Resolves First:</strong> Once all players pass priority without adding anything, only the top item on the stack resolves.",
                "<strong>4. Priority Resets:</strong> Players get another round of priority before the next item below it resolves.",
            ],
            tag="LIFO",
        )
        _render_card(
            "Timing Tip: Instants vs. Sorceries",
            "<strong>Sorceries, Creatures, Artifacts, Enchantments, and Planeswalkers</strong> can normally only be cast during your Main Phase when the stack is empty. <strong>Instants</strong> (and cards with Flash) can be cast anytime you have priority—even in response to an opponent's spell.",
            tag="Timing",
            is_list=False,
        )

    with s_right:
        st.subheader("Example Stack Resolution")
        st.markdown(
            f"""
            <div class="rules-stack-box">
                <div style="font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: {_THEME['accent']}; margin-bottom: 10px;">
                    Top of Stack (Resolves 1st)
                </div>
                <div class="rules-stack-item rules-stack-top">
                    <strong>Player B casts Counterspell</strong><br>
                    Targeting Player A's <em>Lightning Bolt</em>. Resolves first!
                </div>
                <div style="text-align: center; color: {_THEME['muted']}; font-size: 13px; margin: 4px 0 8px 0;">
                    &#8593; Responded on top of &#8593;
                </div>
                <div class="rules-stack-item rules-stack-bot">
                    <strong>Player A casts Lightning Bolt</strong><br>
                    Targeting Player B for 3 damage. Cast first, waits underneath.
                </div>
                <div style="font-size: 13px; color: {_THEME['text']}; margin-top: 12px; padding-top: 10px; border-top: 1px solid {_THEME['card_border']};">
                    <strong>Result:</strong> <em>Counterspell</em> resolves first and counters <em>Lightning Bolt</em>.
                    <em>Lightning Bolt</em> goes to the graveyard without dealing any damage.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# -------------------------------------------------------------
# TAB 3: CARD TYPES, MANA & THE FIVE COLORS
# -------------------------------------------------------------
with tab_cards:
    st.subheader("Types of Cards")
    type_cards = [
        (
            "Lands",
            "Resource",
            "Provide <strong>mana</strong> when tapped to pay for spells. You usually play one land per turn during a main phase.",
        ),
        (
            "Creatures",
            "Permanent",
            "Attack opponents and block attackers. <strong>Power</strong> is combat damage dealt; <strong>Toughness</strong> is damage needed to destroy it.",
        ),
        (
            "Instants",
            "Anytime",
            "Spells playable on either player's turn—including in response to other spells—to deal damage, counter threats, or protect creatures.",
        ),
        (
            "Sorceries",
            "Main Phase",
            "Spells played during your own main phase while the stack is empty for effects like card draw, sweepers, or direct damage.",
        ),
        (
            "Artifacts",
            "Permanent",
            "Objects and Equipment that stay on the battlefield providing ongoing abilities, extra mana, or creature buffs.",
        ),
        (
            "Enchantments",
            "Permanent",
            "Ongoing magical effects that reshape the board or attach to creatures (Auras) to grant advantages or drawbacks.",
        ),
        (
            "Planeswalkers",
            "Permanent",
            "Powerful allies entering with <strong>loyalty counters</strong>. Activate one loyalty ability per turn during your main phase.",
        ),
    ]

    for start in range(0, len(type_cards), 3):
        cols = st.columns(3, gap="medium")
        for col, (t_name, t_tag, t_desc) in zip(cols, type_cards[start : start + 3]):
            with col:
                _render_card(t_name, t_desc, tag=t_tag, is_list=False)

    st.subheader("Understanding Mana Costs")
    m_col1, m_col2 = st.columns(2, gap="medium")
    with m_col1:
        _render_card(
            "Reading Mana Symbols",
            [
                "<strong>Generic Mana (Numbers):</strong> Can be paid with mana of any color.",
                "<strong>Colored Mana (Symbols):</strong> Must be paid with mana of that specific color.",
                "<strong>Example (3W):</strong> Costs 4 mana total—three of any color plus one White mana.",
                "<strong>Tapping:</strong> Turn lands sideways to add mana to your pool.",
            ],
            tag="Costs",
        )
    with m_col2:
        _render_card(
            "Choosing Your Colors",
            [
                "Every color has clear strengths—for example, Red wins fast with damage while Green ramps into huge creatures.",
                "Build around a single color for consistent mana, or combine two or more colors to cover each other's weaknesses.",
            ],
            tag="Color Pie",
        )

    st.subheader("The Five Colors of Magic")
    colors_info = [
        ("White", "#EAB308", "Teamwork, protection, order, efficient removal, and gaining life."),
        ("Blue", "#38BDF8", "Card draw, counterspells, bounce, evasion, and controlling the game."),
        ("Black", "#A855F7", "Power at a cost, sacrifice, graveyard recursion, and creature destruction."),
        ("Red", "#EF4444", "Speed, direct damage (burn), haste, and aggressive early pressure."),
        ("Green", "#22C55E", "Mana acceleration (ramp), +1/+1 growth, and massive creatures."),
    ]
    c_cols = st.columns(5, gap="small")
    for col, (c_name, c_hex, c_desc) in zip(c_cols, colors_info):
        with col:
            st.markdown(
                f"""
                <div class="rules-mana-card" style="border-top: 3px solid {c_hex};">
                    <div class="rules-mana-title">
                        <span class="rules-mana-dot" style="background: {c_hex}; box-shadow: 0 0 8px {c_hex}88;"></span>
                        {c_name}
                    </div>
                    <p class="rules-mana-body">{c_desc}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


# -------------------------------------------------------------
# TAB 4: FORMAT RULES
# -------------------------------------------------------------
with tab_formats:
    st.subheader("Deck Construction Formats")
    st.caption("Compare deck-size limits, copy rules, starting life totals, and legal card pools.")

    f_col1, f_col2 = st.columns(2, gap="large")
    with f_col1:
        _render_card(
            "Standard",
            [
                "<strong>Deck Size:</strong> Minimum 60 cards (no strict max, must be shuffleable).",
                "<strong>Sideboard:</strong> Up to 15 cards.",
                "<strong>Copy Limit:</strong> Up to 4 copies per unique card (unlimited Basic Lands).",
                "<strong>Starting Life:</strong> 20.",
                "<strong>Card Pool:</strong> Rotating recent premier sets (last ~3 years).",
            ],
            tag="60+ Cards · Rotating",
        )
        _render_card(
            "Modern",
            [
                "<strong>Deck Size:</strong> Minimum 60 cards.",
                "<strong>Sideboard:</strong> Up to 15 cards.",
                "<strong>Copy Limit:</strong> Up to 4 copies per unique card.",
                "<strong>Starting Life:</strong> 20.",
                "<strong>Card Pool:</strong> Non-rotating sets from <em>Eighth Edition</em> (2003) onward + Modern Horizons sets.",
            ],
            tag="60+ Cards · Non-Rotating",
        )

    with f_col2:
        _render_card(
            "Commander (EDH)",
            [
                "<strong>Deck Size:</strong> Exactly 100 cards (1 Legendary Commander + 99 main-deck cards).",
                "<strong>Copy Limit:</strong> <strong>Singleton</strong> (max 1 copy per card except Basic Lands).",
                "<strong>Color Identity:</strong> All 99 cards must fit inside your Commander's color identity.",
                "<strong>Starting Life:</strong> 40 (typically 4-player free-for-all).",
                "<strong>Commander Damage:</strong> 21 combat damage from one Commander loses the game.",
            ],
            tag="100 Cards · Singleton",
        )
        _render_card(
            "Pioneer & Pauper",
            [
                "<strong>Pioneer:</strong> 60-card minimum, 4-of limit, using sets from <em>Return to Ravnica</em> (2012) forward.",
                "<strong>Pauper:</strong> 60-card minimum, 4-of limit, where every card must have been printed at <strong>Common</strong> rarity.",
                "<strong>New to MTG?</strong> Preconstructed decks are a great way to jump into Standard or Commander before building from scratch.",
            ],
            tag="60+ Cards",
        )


# -------------------------------------------------------------
# TAB 5: CREATURE KEYWORDS & PLAYSTYLES
# -------------------------------------------------------------
with tab_keywords:
    st.subheader("Common Creature Abilities")
    kw_pairs = [
        (
            "Flying & Reach",
            [
                "<strong>Flying:</strong> Can only be blocked by creatures with Flying or Reach.",
                "<strong>Reach:</strong> Can block creatures with Flying, even without having Flying itself.",
            ],
            "Evasion",
        ),
        (
            "Trample & Lifelink",
            [
                "<strong>Trample:</strong> Excess combat damage beyond blockers' toughness carries over to the defending player or planeswalker.",
                "<strong>Lifelink:</strong> Damage dealt by this creature also gains its controller that much life.",
            ],
            "Combat Math",
        ),
        (
            "Deathtouch & First Strike",
            [
                "<strong>Deathtouch:</strong> Any amount of damage dealt to a creature is lethal.",
                "<strong>First Strike:</strong> Deals combat damage before creatures without First Strike.",
            ],
            "Combat Advantage",
        ),
        (
            "Double Strike & Vigilance",
            [
                "<strong>Double Strike:</strong> Deals combat damage twice—once in the first-strike step and again in regular combat damage.",
                "<strong>Vigilance:</strong> Attacking does not cause this creature to tap, leaving it ready to block.",
            ],
            "Offense & Defense",
        ),
        (
            "Haste & Prowess",
            [
                "<strong>Haste:</strong> Can attack and use tap abilities immediately on the turn it enters.",
                "<strong>Prowess:</strong> Gets +1/+1 until end of turn whenever you cast a noncreature spell.",
            ],
            "Tempo",
        ),
        (
            "Sacrificing a Creature",
            [
                "<strong>Sacrifice:</strong> Choose one of your own permanents and put it into your graveyard (cannot be prevented by Indestructible).",
                "Often used as a cost to draw cards, drain life, or trigger death abilities.",
            ],
            "Resource",
        ),
    ]

    for start in range(0, len(kw_pairs), 2):
        k_col1, k_col2 = st.columns(2, gap="medium")
        for col, (k_title, k_bullets, k_tag) in zip((k_col1, k_col2), kw_pairs[start : start + 2]):
            with col:
                _render_card(k_title, k_bullets, tag=k_tag)

    st.subheader("Deck Playstyles & Archetypes")
    playstyles = [
        ("Aggro", "Fast", "Win quickly with low-cost creatures and burn spells before opponents stabilize."),
        ("Control", "Reactive", "Slow opponents down with counterspells, removal, and card draw, then win with a late finisher."),
        ("Midrange", "Balanced", "Combine early interaction with resilient medium-to-large threats that outvalue aggro."),
        ("Combo", "Synergy", "Assemble two or more cards whose interaction creates a game-winning engine or instant win."),
        ("Lifegain", "Synergy", "Gain life consistently while playing payoffs that grow or trigger whenever you gain life."),
        ("Ramp", "Mana", "Accelerate mana production with lands or mana creatures to cast huge threats ahead of curve."),
    ]
    for start in range(0, len(playstyles), 3):
        p_cols = st.columns(3, gap="medium")
        for col, (p_name, p_tag, p_desc) in zip(p_cols, playstyles[start : start + 3]):
            with col:
                _render_card(p_name, p_desc, tag=p_tag, is_list=False)

    _render_card(
        "More Popular Strategies",
        [
            "<strong>Tokens:</strong> Flood the board with creature tokens created by spells and abilities.",
            "<strong>Mill:</strong> Empty the opponent's library straight into their graveyard.",
            "<strong>Reanimator:</strong> Put huge creatures into your graveyard and return them cheaply.",
            "<strong>Tempo:</strong> Deploy an early threat and protect it with cheap bounce/counters.",
        ],
        tag="Sub-Archetypes",
    )


# -------------------------------------------------------------
# TAB 6: DECK BUILDING BASICS, GLOSSARY & IMPROVEMENT TIPS
# -------------------------------------------------------------
with tab_deck:
    b_col1, b_col2 = st.columns(2, gap="large")

    with b_col1:
        st.subheader("Building Your First Deck")
        _render_card(
            "Five Core Deck-Building Habits",
            [
                "<strong>1. Start with a Plan (or Precon):</strong> Pick a clear win condition or try a preconstructed deck first.",
                "<strong>2. Prioritize Synergy:</strong> Choose cards that reinforce your main strategy instead of unrelated one-offs.",
                "<strong>3. Pack Enough Lands:</strong> A standard 60-card deck typically starts around <strong>24 lands</strong> (36–38 in Commander).",
                "<strong>4. Smooth Your Mana Curve:</strong> Mix cheap early plays, mid-game bridges, and a few top-end finishers so you rarely stall.",
                "<strong>5. Playtest & Refine:</strong> Note dead draws or mana shortages after games and swap underperforming cards.",
            ],
            tag="Fundamentals",
        )

    with b_col2:
        st.subheader("Improving Over Time")
        _render_card(
            "Leveling Up Your Play",
            [
                "<strong>Practice Regularly:</strong> Repetition builds familiarity with phases, priority, and combat math.",
                "<strong>Review Your Games:</strong> After wins and losses, check whether mulligans, land drops, or sequencing decided the game.",
                "<strong>Read Cards Word-for-Word:</strong> Magic is literal—small phrasing differences (like <em>\"when\"</em> vs. <em>\"if\"</em>) matter.",
                "<strong>Ask & Discuss:</strong> Playing with others is the fastest way to spot new lines and synergies.",
            ],
            tag="Practice",
        )

    st.subheader("Common MTG Glossary")
    term_filter = st.text_input(
        "Filter glossary terms",
        placeholder="Search terms (e.g. mill, mulligan, sideboard, curve)...",
        label_visibility="collapsed",
        key="rules_glossary_filter",
    ).strip().lower()

    glossary_groups = [
        (
            "Game Terms",
            [
                ("Topdeck", "Drawing a card from the top of your library—especially the exact answer you needed."),
                ("Mulligan", "Replacing your opening hand before turn 1 by shuffling and redrawing."),
                ("Token", "A permanent (usually a creature) created by a spell or ability rather than a card."),
                ("Graveyard", "The discard/destroyed zone where spent spells and defeated creatures go."),
                ("Scoop", "Informal slang for conceding the game."),
            ],
        ),
        (
            "Deck & Strategy Terms",
            [
                ("Aggro", "An aggressive deck aiming to win as fast as possible."),
                ("Control", "A defensive deck built around answers, removal, and card advantage."),
                ("Combo", "A deck built around specific multi-card interactions that win or lock the game."),
                ("Burn", "Using direct-damage spells to reduce an opponent's life total."),
                ("Mill", "Forcing cards from a player's library directly into their graveyard."),
                ("Ramp", "Generating extra mana early to cast expensive spells ahead of schedule."),
                ("Sideboard", "Up to 15 extra cards swapped in between best-of-three games."),
            ],
        ),
        (
            "Community & Curve Terms",
            [
                ("Mana Curve", "The distribution of mana costs across your deck's spells."),
                ("Reanimator", "Bringing expensive creatures back from the graveyard for cheap."),
                ("Aggro-Control", "Combining early pressure with cheap disruption to stay ahead."),
                ("Tilt", "Letting frustration from a bad draw or play affect your later decisions."),
            ],
        ),
    ]

    g_cols = st.columns(3, gap="medium")
    any_shown = False
    for col, (group_name, entries) in zip(g_cols, glossary_groups):
        matched = [
            f"<strong>{html.escape(term)}:</strong> {html.escape(defn)}"
            for term, defn in entries
            if not term_filter or term_filter in term.lower() or term_filter in defn.lower()
        ]
        if matched:
            any_shown = True
            with col:
                _render_card(group_name, matched, tag=f"{len(matched)} terms")

    if not any_shown:
        st.info("No glossary terms match that search.")


# -------------------------------------------------------------
# CALL TO ACTION
# -------------------------------------------------------------
st.markdown(
    """
    <div class="rules-cta">
        <h3>Ready to Put the Rules Into Practice?</h3>
        <p>Jump into the Deck Builder to generate and refine a legal deck with Rocky, or explore the card catalog.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

cta_l, cta_m1, cta_m2, cta_r = st.columns([1.2, 1.3, 1.3, 1.2])
with cta_m1:
    if st.button("Go to Deck Builder", type="primary", use_container_width=True):
        st.switch_page("app.py")
with cta_m2:
    if st.button("Browse Card Catalog", use_container_width=True):
        st.switch_page("landing.py")
