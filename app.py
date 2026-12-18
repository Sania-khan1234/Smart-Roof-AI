import os
from datetime import datetime
from io import StringIO

import pandas as pd
import plotly.express as px
import streamlit as st
from groq import Groq

# ----------------------------- PAGE SETUP -----------------------------
st.set_page_config(
    page_title="SmartRoof AI",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .stApp { background: #f5f8f4; }
    [data-testid="stSidebar"] { background: #eaf2e8; }
    .main-title { color: #176b45; font-size: 2.25rem; font-weight: 800; }
    .sub-title { color: #52665a; margin-top: -12px; }
    div[data-testid="stMetric"] {
        background: white; border: 1px solid #e1eadf;
        padding: 14px; border-radius: 12px;
    }
    .note { background: #edf6ed; padding: 12px; border-radius: 10px; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">🌱 SmartRoof AI</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">AI-powered smart drip irrigation for urban rooftop vegetable cultivation</div>',
    unsafe_allow_html=True,
)
st.caption("Hackathon MVP • Software simulation only • No physical sensors, pumps, or valves are connected")

# ----------------------------- CONSTANTS -----------------------------
DEFAULT_CROPS = {
    "Tomato": {"threshold": 35, "water_l": 1.5},
    "Spinach": {"threshold": 40, "water_l": 0.8},
    "Coriander": {"threshold": 38, "water_l": 0.6},
    "Lettuce": {"threshold": 42, "water_l": 0.8},
    "Mint": {"threshold": 40, "water_l": 0.7},
}

def init_state():
    if "zones" not in st.session_state:
        st.session_state.zones = [
            {"zone": "Zone 1", "crop": "Tomato", "area": 10.0, "moisture": 24.0,
             "temperature": 34.0, "humidity": 48.0, "rain": 20.0, "enabled": True},
            {"zone": "Zone 2", "crop": "Spinach", "area": 8.0, "moisture": 52.0,
             "temperature": 31.0, "humidity": 55.0, "rain": 45.0, "enabled": True},
            {"zone": "Zone 3", "crop": "Coriander", "area": 6.0, "moisture": 33.0,
             "temperature": 32.0, "humidity": 50.0, "rain": 10.0, "enabled": True},
        ]
    if "tank" not in st.session_state:
        st.session_state.tank = 100.0
    if "history" not in st.session_state:
        st.session_state.history = []
    if "chat" not in st.session_state:
        st.session_state.chat = []

init_state()

def recommendation(zone, tank):
    crop = zone["crop"]
    threshold = DEFAULT_CROPS.get(crop, {"threshold": 40, "water_l": 0.8})["threshold"]
    base_l = DEFAULT_CROPS.get(crop, {"threshold": 40, "water_l": 0.8})["water_l"]
    reasons = []
    if not zone["enabled"]:
        return {"status": "Zone disabled", "litres": 0.0,
                "reason": "This zone is disabled. Enable it before scheduling irrigation."}
    if tank < 5:
        return {"status": "Water unavailable", "litres": 0.0,
                "reason": "The simulated tank is nearly empty. Refill it before irrigation."}
    if zone["rain"] >= 70:
        return {"status": "Wait and reassess", "litres": 0.0,
                "reason": "High simulated rain probability. Recheck soil moisture and local weather before watering."}
    if zone["moisture"] >= threshold:
        return {"status": "No irrigation needed", "litres": 0.0,
                "reason": f"Soil moisture is {zone['moisture']:.0f}%, above the illustrative {threshold}% trigger for {crop}."}

    deficit = max(0, threshold - zone["moisture"])
    litres = min(base_l * max(0.5, deficit / 15), tank)
    reasons.append(f"Soil moisture ({zone['moisture']:.0f}%) is below the illustrative {threshold}% trigger.")
    if zone["temperature"] >= 33:
        reasons.append("High rooftop temperature may increase water loss.")
    if zone["humidity"] < 40:
        reasons.append("Low relative humidity may increase evaporation.")
    if zone["rain"] >= 40:
        reasons.append("Some rain is possible, so use a conservative watering amount.")
    return {"status": "Irrigation recommended", "litres": round(litres, 2),
            "reason": " ".join(reasons)}

# ----------------------------- SIDEBAR -----------------------------
with st.sidebar:
    st.header("⚙️ Garden settings")
    groq_key = st.text_input("Groq API key (optional)", type="password",
                             help="Paste your key for the AI Gardening Assistant. It is used for this app session.")
    model = st.selectbox("Groq model", ["openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b"])
    st.divider()
    st.markdown("**Water tank**")
    st.metric("Available water", f"{st.session_state.tank:.1f} L")
    refill = st.button("Refill simulated tank (+50 L)", use_container_width=True)
    if refill:
        st.session_state.tank = min(200.0, st.session_state.tank + 50.0)
        st.success("Simulated tank refilled.")
        st.rerun()
    st.caption("All readings and control actions are simulated.")

# ----------------------------- NAVIGATION -----------------------------
pages = ["Dashboard", "Garden & Sensors", "Irrigation Control", "AI Gardening Assistant", "Sustainability", "Analytics"]
page = st.radio("Navigation", pages, horizontal=True, label_visibility="collapsed")
st.divider()

# ----------------------------- DASHBOARD -----------------------------
if page == "Dashboard":
    zones = st.session_state.zones
    avg_moisture = sum(z["moisture"] for z in zones) / max(1, len(zones))
    avg_temp = sum(z["temperature"] for z in zones) / max(1, len(zones))
    avg_humidity = sum(z["humidity"] for z in zones) / max(1, len(zones))
    total_area = sum(z["area"] for z in zones)
    total_water = sum(x["litres"] for x in st.session_state.history)
    alerts = [z for z in zones if recommendation(z, st.session_state.tank)["status"] == "Irrigation recommended"]

    st.subheader("Garden overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rooftop garden area", f"{total_area:.1f} m²")
    c2.metric("Cultivation zones", len(zones))
    c3.metric("Average soil moisture", f"{avg_moisture:.1f}%")
    c4.metric("Water tank", f"{st.session_state.tank:.1f} L")
    c5, c6, c7 = st.columns(3)
    c5.metric("Rooftop temperature", f"{avg_temp:.1f} °C")
    c6.metric("Relative humidity", f"{avg_humidity:.1f}%")
    c7.metric("Simulated water used", f"{total_water:.1f} L")

    st.subheader("Zone status")
    for z in zones:
        rec = recommendation(z, st.session_state.tank)
        with st.container(border=True):
            left, mid, right = st.columns([2, 2, 3])
            left.markdown(f"**{z['zone']} – {z['crop']}**")
            left.caption(f"{z['area']} m² • {'Enabled' if z['enabled'] else 'Disabled'}")
            mid.metric("Soil moisture", f"{z['moisture']:.0f}%")
            if rec["status"] == "Irrigation recommended":
                right.warning(f"{rec['status']} · {rec['litres']} L")
            elif rec["status"] in ["No irrigation needed", "Wait and reassess"]:
                right.success(rec["status"])
            else:
                right.info(rec["status"])
            right.caption(rec["reason"])

    st.info(f"{len(alerts)} zone(s) currently have an irrigation recommendation. Values are simulated, not live sensor measurements.")

# ----------------------------- GARDEN AND SENSORS -----------------------------
elif page == "Garden & Sensors":
    st.subheader("Manage vegetable zones and simulated sensor readings")
    st.markdown('<div class="note">Adjust the sliders to simulate different rooftop and soil conditions. Crop thresholds are illustrative and need agronomic validation.</div>', unsafe_allow_html=True)
    for i, z in enumerate(st.session_state.zones):
        with st.expander(f"{z['zone']} – {z['crop']}", expanded=(i == 0)):
            a, b, c = st.columns(3)
            z["crop"] = a.selectbox("Crop", list(DEFAULT_CROPS.keys()) + ["Other"], index=(list(DEFAULT_CROPS.keys()) + ["Other"]).index(z["crop"]) if z["crop"] in list(DEFAULT_CROPS.keys()) + ["Other"] else 0, key=f"crop_{i}")
            z["area"] = b.number_input("Area (m²)", min_value=0.5, max_value=500.0, value=float(z["area"]), step=0.5, key=f"area_{i}")
            z["enabled"] = c.checkbox("Irrigation zone enabled", value=bool(z["enabled"]), key=f"enabled_{i}")
            d, e, f = st.columns(3)
            z["moisture"] = d.slider("Soil moisture (%)", 0, 100, int(z["moisture"]), key=f"moist_{i}")
            z["temperature"] = e.slider("Temperature (°C)", 0, 55, int(z["temperature"]), key=f"temp_{i}")
            z["humidity"] = f.slider("Relative humidity (%)", 0, 100, int(z["humidity"]), key=f"humid_{i}")
            z["rain"] = st.slider("Rain probability (%)", 0, 100, int(z["rain"]), key=f"rain_{i}")
            st.caption("These controls modify simulated data only.")

    with st.form("add_zone_form"):
        st.markdown("**Add a new vegetable zone**")
        n1, n2, n3 = st.columns(3)
        new_name = n1.text_input("Zone name", placeholder="e.g. Zone 4")
        new_crop = n2.selectbox("Vegetable", list(DEFAULT_CROPS.keys()))
        new_area = n3.number_input("Area (m²)", min_value=0.5, value=5.0, step=0.5)
        add = st.form_submit_button("Add zone")
        if add:
            if not new_name.strip():
                st.error("Please enter a zone name.")
            elif any(x["zone"].lower() == new_name.strip().lower() for x in st.session_state.zones):
                st.error("A zone with this name already exists.")
            else:
                st.session_state.zones.append({
                    "zone": new_name.strip(), "crop": new_crop, "area": float(new_area),
                    "moisture": 45.0, "temperature": 30.0, "humidity": 50.0,
                    "rain": 20.0, "enabled": True
                })
                st.success("Zone added with simulated starting readings.")
                st.rerun()

# ----------------------------- IRRIGATION CONTROL -----------------------------
elif page == "Irrigation Control":
    st.subheader("Irrigation recommendations and virtual controls")
    st.warning("Demo mode: buttons below update simulated values only. They do not operate real pumps, valves, or irrigation equipment.")
    for i, z in enumerate(st.session_state.zones):
        rec = recommendation(z, st.session_state.tank)
        with st.container(border=True):
            st.markdown(f"### {z['zone']} – {z['crop']}")
            st.write(f"**Decision:** {rec['status']}")
            st.write(rec["reason"])
            st.write(f"**Suggested simulated volume:** {rec['litres']:.2f} L")
            col1, col2 = st.columns(2)
            if rec["litres"] > 0:
                if col1.button(f"Run virtual watering – {z['zone']}", key=f"water_{i}"):
                    amount = min(rec["litres"], st.session_state.tank)
                    before = z["moisture"]
                    z["moisture"] = min(100.0, z["moisture"] + amount * 8)
                    st.session_state.tank = max(0.0, st.session_state.tank - amount)
                    st.session_state.history.append({
                        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "zone": z["zone"], "crop": z["crop"], "litres": round(amount, 2),
                        "moisture_before": round(before, 1), "moisture_after": round(z["moisture"], 1)
                    })
                    st.success(f"Virtual cycle completed: {amount:.2f} L simulated.")
                    st.rerun()
            else:
                col1.button(f"No watering available – {z['zone']}", key=f"disabled_{i}", disabled=True)
            col2.metric("Current tank", f"{st.session_state.tank:.1f} L")
            st.caption("Reassess soil moisture after the next suitable interval. The moisture increase is a simplified demo assumption, not a calibrated soil-water model.")

# ----------------------------- AI ASSISTANT -----------------------------
elif page == "AI Gardening Assistant":
    st.subheader("Ask the SmartRoof AI gardening assistant")
    st.write("Ask about rooftop vegetables, irrigation, heat stress, composting, rainwater harvesting, and climate-smart gardening.")
    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    question = st.chat_input("e.g. How can I reduce heat stress in rooftop tomatoes?")
    if question:
        st.session_state.chat.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            if not groq_key:
                answer = "Add your Groq API key in the left sidebar to use the AI assistant. The dashboard and irrigation simulator work without it."
                st.info(answer)
            else:
                try:
                    garden_context = "\n".join(
                        f"{z['zone']}: {z['crop']}, soil moisture {z['moisture']}%, "
                        f"temperature {z['temperature']} C, humidity {z['humidity']}%, "
                        f"rain probability {z['rain']}%, enabled={z['enabled']}"
                        for z in st.session_state.zones
                    )
                    client = Groq(api_key=groq_key)
                    response = client.chat.completions.create(
                        model=model,
                        messages=[
                            {"role": "system", "content": (
                                "You are SmartRoof AI, a careful rooftop vegetable gardening assistant. "
                                "Give practical, concise, climate-smart advice. Do not claim to control hardware. "
                                "Treat supplied sensor readings as simulated. State when advice depends on local "
                                "conditions or expert agronomic validation. Avoid unsupported guarantees."
                            )},
                            {"role": "user", "content": f"Current simulated garden data:\n{garden_context}\n\nQuestion: {question}"}
                        ],
                        temperature=0.5,
                        max_tokens=700,
                    )
                    answer = response.choices[0].message.content or "No response returned."
                    st.markdown(answer)
                except Exception as e:
                    answer = f"Groq request failed: {str(e)}. Check your API key, selected model, internet connection, and account limits."
                    st.error(answer)
        st.session_state.chat.append({"role": "assistant", "content": answer})

# ----------------------------- SUSTAINABILITY -----------------------------
elif page == "Sustainability":
    st.subheader("Climate change and sustainability")
    total_used = sum(x["litres"] for x in st.session_state.history)
    total_area = sum(z["area"] for z in st.session_state.zones)
    m1, m2, m3 = st.columns(3)
    m1.metric("Simulated irrigation water applied", f"{total_used:.1f} L")
    m2.metric("Active garden area", f"{sum(z['area'] for z in st.session_state.zones if z['enabled']):.1f} m²")
    m3.metric("Irrigation events", len(st.session_state.history))
    st.markdown("### Sustainability practices")
    practices = [
        ("💧 Water efficiency", "Use drip lines, mulch, check leaks, and irrigate based on soil moisture rather than a fixed daily schedule."),
        ("🌧️ Rainwater harvesting", "Collect rooftop rainwater where safe and lawful; use covered storage and filter debris. Check water quality before edible-crop use."),
        ("🌡️ Rooftop heat mitigation", "Use shade nets when appropriate, mulch containers, group plants thoughtfully, and avoid overheating root containers."),
        ("♻️ Organic composting", "Compost suitable kitchen and garden waste to return organic matter to growing media. Avoid meat, dairy, and contaminated waste in simple home compost systems."),
        ("🐝 Biodiversity", "Include locally suitable flowering plants to support pollinators and beneficial insects; avoid pesticide overuse."),
        ("🥬 Urban food resilience", "Grow suitable seasonal vegetables locally to improve access to fresh produce and build household growing skills."),
        ("☀️ Solar-powered irrigation", "A future solar pump could reduce grid electricity use; measure pump energy before claiming emissions benefits."),
    ]
    for title, description in practices:
        with st.expander(title):
            st.write(description)
    st.info(
        "Impact measurement: record actual water applied, crop survival, harvest weight, compost mass, "
        "and pump electricity during a real pilot. This demo does not calculate verified water savings, "
        "carbon reductions, or crop yields."
    )

# ----------------------------- ANALYTICS -----------------------------
elif page == "Analytics":
    st.subheader("Irrigation analytics and reports")
    if not st.session_state.history:
        st.info("No virtual irrigation events yet. Go to Irrigation Control and run a simulated watering cycle to create data.")
    else:
        df = pd.DataFrame(st.session_state.history)
        df["time"] = pd.to_datetime(df["time"])
        c1, c2 = st.columns(2)
        with c1:
            fig = px.bar(df, x="zone", y="litres", color="crop",
                         title="Simulated water applied by zone", labels={"litres": "Water (L)"})
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            fig2 = px.line(df.sort_values("time"), x="time", y="moisture_after",
                           color="zone", markers=True, title="Soil moisture after virtual irrigation",
                           labels={"moisture_after": "Moisture (%)", "time": "Time"})
            st.plotly_chart(fig2, use_container_width=True)
        st.dataframe(df, use_container_width=True)
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button("Download irrigation history (CSV)", csv,
                           file_name="smartroof_irrigation_history.csv", mime="text/csv")

st.divider()
st.caption("SmartRoof AI MVP | Simulated readings and virtual irrigation only | Validate crop thresholds and irrigation volumes before real-world deployment.")
