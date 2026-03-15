import streamlit as st
import pandas as pd
import time
import json
import os

st.set_page_config(page_title="SmartDine POS", layout="wide", page_icon="🍽️", initial_sidebar_state="collapsed")

# Custom CSS for Playfair Display, Figtree & Warm Gold
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Figtree:wght@300;400;600;700&family=Playfair+Display:ital,wght@0,600;0,700;1,600&display=swap');

html, body, [class*="st-"] {
    font-family: 'Figtree', sans-serif !important;
}
/* Main background and text */
.stApp {
    background-color: #fcfbf8;
}
/* Override primary button color to Warm Gold */
div.stButton > button[kind="primary"] {
    background-color: #D4AF37;
    color: white;
    border: none;
    font-weight: 600;
}
div.stButton > button[kind="primary"]:hover {
    background-color: #C5A028;
    color: white;
}
div.stButton > button[kind="secondary"] {
    border: 1px solid #D4AF37;
    color: #D4AF37;
    font-weight: 600;
}
div.stButton > button[kind="secondary"]:hover {
    border: 1px solid #C5A028;
    color: #C5A028;
    background-color: rgba(212, 175, 55, 0.05);
}
/* Premium Serif Headings */
h1, h2, h3 {
    font-family: 'Playfair Display', serif !important;
    color: #2c2a26;
}
h4, h5 {
    color: #2c2a26;
    font-weight: 700 !important;
}
.gold-text {
    color: #D4AF37;
}
/* Custom Receipt card */
.receipt-card {
    max-width: 600px;
    margin: 0 auto;
    background: white;
    padding: 2.5rem;
    border-radius: 12px;
    box-shadow: 0 8px 30px rgba(0,0,0,0.08);
    border-top: 6px solid #D4AF37;
}
.receipt-row {
    display: flex;
    justify-content: space-between;
    padding: 8px 0;
    border-bottom: 1px dashed #eee;
}
.receipt-row.total {
    border-bottom: none;
    font-weight: bold;
    font-size: 1.2rem;
    margin-top: 10px;
}
</style>
""", unsafe_allow_html=True)

# ---------------- DATA ----------------
@st.cache_data
def load_menu_data():
    file_path = os.path.join(os.path.dirname(__file__), 'menu.json')
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data['moods'], data['items']

moods, menu = load_menu_data()

# ---------------- SESSION STATE ----------------
if "members" not in st.session_state:
    st.session_state.members = []

if "orders" not in st.session_state:
    st.session_state.orders = []

if "mood_count" not in st.session_state:
    st.session_state.mood_count = {m:0 for m in moods}

if "sel_mood" not in st.session_state:
    st.session_state.sel_mood = "happy"

if "show_receipt" not in st.session_state:
    st.session_state.show_receipt = False

# ---------------- DIALOGS ----------------
@st.dialog("🛒 Add to Order Menu")
def order_dialog(item_name, price):
    st.markdown(f"### {item_name}")
    st.write(f"**Price:** {price} ฿")
    
    qty = st.number_input("Quantity", min_value=1, max_value=20, value=1)
    
    options = ["Shared"] + st.session_state.members
    who = st.selectbox("Who is eating?", options)
    
    if st.button("Add to Order", type="primary", use_container_width=True):
        st.session_state.orders.append({
            "Menu": item_name,
            "Price": price,
            "Qty": qty,
            "Eater": who,
            "Total": price * qty
        })
        st.toast(f"Added {qty}x {item_name} to cart!", icon="✅")
        st.rerun()

@st.dialog("📊 Mood Analytics")
def analytics_dialog():
    st.markdown("### Emotion Trends")
    st.write("Overview of moods processed through SmartDine POS:")
    
    active_moods = {k: v for k, v in st.session_state.mood_count.items() if v > 0}
    if not active_moods:
        st.info("No mood data has been collected yet. Please use the POS to see data.")
    else:
        chart_data = pd.DataFrame({
            "Mood": list(active_moods.keys()),
            "Count": list(active_moods.values())
        })
        st.bar_chart(chart_data.set_index("Mood"), color="#D4AF37")

# ---------------- MAIN APP ----------------
if not st.session_state.show_receipt:
    # ---------------- HEADER ----------------
    st.markdown("<h1 style='text-align: center; margin-bottom: 0px;'>🍽️ SmartDine <span class='gold-text'>POS</span></h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #666;'>Bring your mood to life with our culinary recommendations.</p>", unsafe_allow_html=True)
    st.divider()

    # ---------------- TWO COLUMN LAYOUT ----------------
    col_menu, col_pos = st.columns([2, 1], gap="large")

    with col_menu:
        st.subheader("1. Setup Table Members")
        
        m1, m2 = st.columns([3,1])
        with m1:
            new_member = st.text_input("Member Name", placeholder="Enter name (e.g., Alice)...", label_visibility="collapsed")
        with m2:
            if st.button("Add Member", type="secondary", use_container_width=True) and new_member:
                if new_member not in st.session_state.members:
                    st.session_state.members.append(new_member)
        
        if st.session_state.members:
            st.caption("Active Members: " + ", ".join(st.session_state.members))
        
        st.markdown("<br>", unsafe_allow_html=True)
        st.subheader("2. Filter Menu by Table Mood")
        
        # New Interactive Pills
        sel = st.pills("Select the atmosphere", moods, selection_mode="single", default=st.session_state.sel_mood)
        # Handle mood change
        if sel and sel != st.session_state.sel_mood:
            st.session_state.sel_mood = sel
            st.session_state.mood_count[sel] += 1
        
        st.markdown("<br>", unsafe_allow_html=True)
        # Use sel for display if sel is not None, else previous
        display_mood = sel if sel else st.session_state.sel_mood
        st.subheader(f"Recommended for '{display_mood}' 🪄")
        
        # Filter menu list
        rec = [m for m in menu if display_mood in m["tags"]]
        rec = sorted(rec, key=lambda x: x["price"])
        
        if rec:
            rows = [rec[i:i+3] for i in range(0, len(rec), 3)]
            for row in rows:
                cols = st.columns(3)
                for idx, item in enumerate(row):
                    with cols[idx]:
                        with st.container(border=True):
                            st.markdown(f"**{item['name']}**")
                            st.markdown(f"<span class='gold-text'>{item['price']} ฿</span>", unsafe_allow_html=True)
                            if st.button("Order", key=f"btn_{item['name']}", type="secondary", use_container_width=True):
                                order_dialog(item["name"], item["price"])
        else:
            st.info("No recommendations found for this mood.")
            
        st.markdown("---")
        if st.button("📊 View Live Mood Analytics", type="secondary"):
            analytics_dialog()

    with col_pos:
        st.subheader("🛒 Order Summary")
        
        if not st.session_state.orders:
            st.info("No items added yet.")
        else:
            for i, o in enumerate(st.session_state.orders):
                with st.container(border=True):
                    st.markdown(f"**{o['Qty']}x {o['Menu']}**")
                    c1, c2 = st.columns([1,1])
                    c1.caption(f"For: {o['Eater']}")
                    c2.markdown(f"<p style='text-align:right;'>{o['Total']} ฿</p>", unsafe_allow_html=True)
            
            subtotal = sum(o["Total"] for o in st.session_state.orders)
            vat = subtotal * 0.07
            service = subtotal * 0.10
            total = subtotal + vat + service
            
            st.divider()
            st.markdown(f"**Subtotal:** {subtotal:.2f} ฿")
            st.markdown(f"**VAT (7%):** {vat:.2f} ฿")
            st.markdown(f"**Service (10%):** {service:.2f} ฿")
            st.markdown(f"<h3 class='gold-text' style='text-align:right;'>Total: {total:.2f} ฿</h3>", unsafe_allow_html=True)
            
            if st.button("Place Order", type="primary", use_container_width=True):
                st.session_state.show_receipt = True
                st.rerun()

else:
    # ---------------- RECEIPT VIEW ----------------
    st.markdown("<div style='text-align: center; margin-top: 50px;'>", unsafe_allow_html=True)
    st.markdown("<h1 style='font-size: 5rem; margin-bottom:0;'>👨‍🍳</h1>", unsafe_allow_html=True)
    st.markdown("<h2 class='gold-text'>We have received your order!</h2>", unsafe_allow_html=True)
    st.markdown("<p style='font-size: 1.2rem; color: #555;'>Thank you for dining with SmartDine POS. The kitchen is preparing your dishes.</p>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Render Custom Receipt
    st.markdown("<div class='receipt-card'>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align: center; margin-bottom: 20px; color: #D4AF37;'>--- Official Receipt ---</h3>", unsafe_allow_html=True)
    
    subtotal = sum(o["Total"] for o in st.session_state.orders)
    for o in st.session_state.orders:
        st.markdown(f"<div class='receipt-row'><span>{o['Qty']}x <b>{o['Menu']}</b> <small>({o['Eater']})</small></span><span>{o['Total']} ฿</span></div>", unsafe_allow_html=True)
        
    vat = subtotal * 0.07
    service = subtotal * 0.10
    total = subtotal + vat + service
    
    st.markdown("<div style='margin-top: 15px; border-top: 2px solid #333; padding-top: 15px;'></div>", unsafe_allow_html=True)
    st.markdown(f"<div class='receipt-row'><span>Subtotal</span><span>{subtotal:.2f} ฿</span></div>", unsafe_allow_html=True)
    st.markdown(f"<div class='receipt-row'><span>VAT (7%)</span><span>{vat:.2f} ฿</span></div>", unsafe_allow_html=True)
    st.markdown(f"<div class='receipt-row'><span>Service (10%)</span><span>{service:.2f} ฿</span></div>", unsafe_allow_html=True)
    st.markdown(f"<div class='receipt-row total'><span class='gold-text'>Total</span><span class='gold-text'>{total:.2f} ฿</span></div>", unsafe_allow_html=True)
    
    st.markdown("</div>", unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1,1,1])
    with c2:
        if st.button("Start New Order", type="primary", use_container_width=True):
            st.session_state.orders = []
            st.session_state.show_receipt = False
            st.rerun()