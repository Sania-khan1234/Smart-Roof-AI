
import os
from datetime import datetime

import pandas as pd
import streamlit as st
from groq import Groq

# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="SmartRoof AI",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
.stApp {
    background-color: #f5f8f4;
}
[data-testid="stSidebar"] {
    background-color: #eaf2e8;
}
.main-title {
    color: #176b45;
    font-size: 2.25rem;
    font-weight: 800;
}
.sub-title {
    color: #52665a;
    margin-top: -12px;
}
div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #e1eadf;
    padding: 14px;
    border-radius: 12px;
}
.note {
    background: #edf6ed;
    padding: 12px;
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="main-title">🌱 SmartRoof AI</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">AI-Powered Smart Drip Irrigation for Urban Rooftop Vegetable Cultivation</div>',
    unsafe_allow_html=True
)

st.caption(
    "Hackathon MVP | Simulated sensors | No physical hardware connected"
)

# =========================================================
# 2. CROP CONFIGURATION
# =========================================================

DEFAULT_CROPS = {
    "Tomato": {"threshold": 35, "water_l": 1.5},
    "Spinach": {"threshold": 40, "water_l": 0.8},
    "Coriander": {"threshold": 38, "water_l": 0.6},
    "Lettuce": {"threshold": 42, "water_l": 0.8},
    "Mint": {"threshold": 40, "water_l": 0.7}
}

# =========================================================
# 3. SESSION STATE
# =========================================================

def init_state():

    if "zones" not in st.session_state:

        st.session_state.zones = [
            {
                "zone": "Zone 1",
                "crop": "Tomato",
                "area": 10.0,
                "moisture": 24.0,
                "temperature": 34.0,
                "humidity": 48.0,
                "rain": 20.0,
                "enabled": True
            },
            {
                "zone": "Zone 2",
                "crop": "Spinach",
                "area": 8.0,
                "moisture": 52.0,
                "temperature": 31.0,
                "humidity": 55.0,
                "rain": 45.0,
                "enabled": True
            },
            {
                "zone": "Zone 3",
                "crop": "Coriander",
                "area": 6.0,
                "moisture": 33.0,
                "temperature": 32.0,
                "humidity": 50.0,
                "rain": 10.0,
                "enabled": True
            }
        ]

    if "tank" not in st.session_state:
        st.session_state.tank = 100.0

    if "history" not in st.session_state:
        st.session_state.history = []

    if "chat" not in st.session_state:
        st.session_state.chat = []


init_state()

# =========================================================
# 4. IRRIGATION DECISION ENGINE
# =========================================================

def recommendation(zone, tank):

    crop = zone["crop"]

    crop_data = DEFAULT_CROPS.get(
        crop,
        {"threshold": 40, "water_l": 0.8}
    )

    threshold = crop_data["threshold"]
    base_litres = crop_data["water_l"]

    if not zone["enabled"]:
        return {
            "status": "Zone disabled",
            "litres": 0.0,
            "reason": "This irrigation zone is disabled."
        }

    if tank < 5:
        return {
            "status": "Water unavailable",
            "litres": 0.0,
            "reason": "The water tank is nearly empty. Refill it."
        }

    if zone["rain"] >= 70:
        return {
            "status": "Wait and reassess",
            "litres": 0.0,
            "reason": "High simulated rainfall probability. Recheck soil moisture before watering."
        }

    if zone["moisture"] >= threshold:
        return {
            "status": "No irrigation needed",
            "litres": 0.0,
            "reason": f"Soil moisture is above the illustrative {threshold}% trigger for {crop}."
        }

    deficit = threshold - zone["moisture"]

    litres = min(
        base_litres * max(0.5, deficit / 15),
        tank
    )

    reasons = [
        f"Soil moisture is {zone['moisture']:.0f}%, below the illustrative {threshold}% trigger."
    ]

    if zone["temperature"] >= 33:
        reasons.append("High rooftop temperature may increase water loss.")

    if zone["humidity"] < 40:
        reasons.append("Low humidity may increase evaporation.")

    if zone["rain"] >= 40:
        reasons.append("Some rainfall is possible, so a conservative amount is suggested.")

    return {
        "status": "Irrigation recommended",
        "litres": round(litres, 2),
        "reason": " ".join(reasons)
    }


# =========================================================
# 5. GROQ API CONFIGURATION
# =========================================================

try:
    groq_key = st.secrets.get("GROQ_API_KEY", "")
    default_model = st.secrets.get(
        "GROQ_MODEL",
        "openai/gpt-oss-20b"
    )
except Exception:
    groq_key = os.getenv("GROQ_API_KEY", "")
    default_model = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-20b"
    )

# =========================================================
# 6. SIDEBAR
# =========================================================

with st.sidebar:

    st.header("⚙️ Garden Settings")

    # API key can be entered here if Streamlit Secrets is not configured.
    groq_key = st.text_input(
        "Groq API Key (optional)",
        value=groq_key,
        type="password"
    )

    model = st.selectbox(
        "AI Model",
        ["openai/gpt-oss-20b", "openai/gpt-oss-120b"],
        index=0
    )

    st.divider()

    st.subheader("Water Tank")

    st.metric(
        "Available Water",
        f"{st.session_state.tank:.1f} L"
    )

    if st.button("Refill Tank (+50 L)", use_container_width=True):

        st.session_state.tank = min(
            200.0,
            st.session_state.tank + 50.0
        )

        st.rerun()

    st.caption("All readings and irrigation operations are simulated.")

# =========================================================
# 7. NAVIGATION
# =========================================================

pages = [
    "Dashboard",
    "Garden & Sensors",
    "Irrigation Control",
    "AI Gardening Assistant",
    "Sustainability",
    "Analytics"
]

page = st.radio(
    "Navigation",
    pages,
    horizontal=True,
    label_visibility="collapsed"
)

st.divider()

# =========================================================
# 8. DASHBOARD
# =========================================================

if page == "Dashboard":

    zones = st.session_state.zones

    avg_moisture = sum(
        z["moisture"] for z in zones
    ) / max(1, len(zones))

    avg_temp = sum(
        z["temperature"] for z in zones
    ) / max(1, len(zones))

    avg_humidity = sum(
        z["humidity"] for z in zones
    ) / max(1, len(zones))

    total_area = sum(
        z["area"] for z in zones
    )

    total_water = sum(
        x["litres"] for x in st.session_state.history
    )

    alerts = [
        z for z in zones
        if recommendation(z, st.session_state.tank)["status"]
        == "Irrigation recommended"
    ]

    st.subheader("Garden Overview")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Garden Area", f"{total_area:.1f} m²")
    c2.metric("Vegetable Zones", len(zones))
    c3.metric("Average Moisture", f"{avg_moisture:.1f}%")
    c4.metric("Water Tank", f"{st.session_state.tank:.1f} L")

    c5, c6, c7 = st.columns(3)

    c5.metric("Temperature", f"{avg_temp:.1f} °C")
    c6.metric("Humidity", f"{avg_humidity:.1f}%")
    c7.metric("Simulated Water Used", f"{total_water:.1f} L")

    st.subheader("Vegetable Zone Status")

    for z in zones:

        rec = recommendation(z, st.session_state.tank)

        with st.container(border=True):

            left, mid, right = st.columns([2, 2, 3])

            left.markdown(
                f"**{z['zone']} – {z['crop']}**"
            )

            left.caption(
                f"{z['area']} m² | "
                f"{'Enabled' if z['enabled'] else 'Disabled'}"
            )

            mid.metric(
                "Soil Moisture",
                f"{z['moisture']:.0f}%"
            )

            if rec["status"] == "Irrigation recommended":
                right.warning(
                    f"{rec['status']} | {rec['litres']} L"
                )

            elif rec["status"] in [
                "No irrigation needed",
                "Wait and reassess"
            ]:
                right.success(rec["status"])

            else:
                right.info(rec["status"])

            right.caption(rec["reason"])

    st.info(
        f"{len(alerts)} zone(s) currently need irrigation attention. "
        "All readings are simulated."
    )

# =========================================================
# 9. GARDEN AND SENSOR MANAGEMENT
# =========================================================

elif page == "Garden & Sensors":

    st.subheader("Vegetable Management and Sensor Monitoring")

    st.markdown(
        '<div class="note">Adjust simulated sensor readings and manage your rooftop vegetable zones.</div>',
        unsafe_allow_html=True
    )

    for i, z in enumerate(st.session_state.zones):

        with st.expander(
            f"{z['zone']} – {z['crop']}",
            expanded=(i == 0)
        ):

            a, b, c = st.columns(3)

            crop_options = list(DEFAULT_CROPS.keys()) + ["Other"]

            current_crop = (
                z["crop"]
                if z["crop"] in crop_options
                else "Other"
            )

            z["crop"] = a.selectbox(
                "Crop",
                crop_options,
                index=crop_options.index(current_crop),
                key=f"crop_{i}"
            )

            z["area"] = b.number_input(
                "Area (m²)",
                min_value=0.5,
                max_value=500.0,
                value=float(z["area"]),
                step=0.5,
                key=f"area_{i}"
            )

            z["enabled"] = c.checkbox(
                "Irrigation Enabled",
                value=bool(z["enabled"]),
                key=f"enabled_{i}"
            )

            d, e, f = st.columns(3)

            z["moisture"] = d.slider(
                "Soil Moisture (%)",
                0, 100,
                int(z["moisture"]),
                key=f"moist_{i}"
            )

            z["temperature"] = e.slider(
                "Temperature (°C)",
                0, 55,
                int(z["temperature"]),
                key=f"temp_{i}"
            )

            z["humidity"] = f.slider(
                "Humidity (%)",
                0, 100,
                int(z["humidity"]),
                key=f"humid_{i}"
            )

            z["rain"] = st.slider(
                "Rain Probability (%)",
                0, 100,
                int(z["rain"]),
                key=f"rain_{i}"
            )

            st.caption("These readings are simulated, not live sensor data.")

    st.divider()

    st.subheader("Add a Vegetable Zone")

    with st.form("add_zone_form"):

        n1, n2, n3 = st.columns(3)

        new_name = n1.text_input(
            "Zone Name",
            placeholder="e.g. Zone 4"
        )

        new_crop = n2.selectbox(
            "Vegetable",
            list(DEFAULT_CROPS.keys())
        )

        new_area = n3.number_input(
            "Area (m²)",
            min_value=0.5,
            value=5.0,
            step=0.5
        )

        add = st.form_submit_button("Add Zone")

        if add:

            if not new_name.strip():

                st.error("Please enter a zone name.")

            elif any(
                x["zone"].lower() == new_name.strip().lower()
                for x in st.session_state.zones
            ):

                st.error("This zone name already exists.")

            else:

                st.session_state.zones.append({
                    "zone": new_name.strip(),
                    "crop": new_crop,
                    "area": float(new_area),
                    "moisture": 45.0,
                    "temperature": 30.0,
                    "humidity": 50.0,
                    "rain": 20.0,
                    "enabled": True
                })

                st.success("New vegetable zone added.")
                st.rerun()

# =========================================================
# 10. VIRTUAL IRRIGATION CONTROL
# =========================================================

elif page == "Irrigation Control":

    st.subheader("Smart Irrigation Recommendations")

    st.warning(
        "Simulation mode only. These controls do not operate physical pumps or valves."
    )

    for i, z in enumerate(st.session_state.zones):

        rec = recommendation(
            z,
            st.session_state.tank
        )

        with st.container(border=True):

            st.markdown(
                f"### {z['zone']} – {z['crop']}"
            )

            st.write(f"**Decision:** {rec['status']}")

            st.write(rec["reason"])

            st.write(
                f"**Suggested Water:** {rec['litres']:.2f} L"
            )

            col1, col2 = st.columns(2)

            if rec["litres"] > 0:

                if col1.button(
                    f"Start Virtual Irrigation – {z['zone']}",
                    key=f"water_{i}"
                ):

                    amount = min(
                        rec["litres"],
                        st.session_state.tank
                    )

                    before = z["moisture"]

                    z["moisture"] = min(
                        100.0,
                        z["moisture"] + amount * 8
                    )

                    st.session_state.tank = max(
                        0.0,
                        st.session_state.tank - amount
                    )

                    st.session_state.history.append({
                        "time": datetime.now().strftime(
                            "%Y-%m-%d %H:%M:%S"
                        ),
                        "zone": z["zone"],
                        "crop": z["crop"],
                        "litres": round(amount, 2),
                        "moisture_before": round(before, 1),
                        "moisture_after": round(z["moisture"], 1)
                    })

                    st.success(
                        f"Virtual irrigation completed: {amount:.2f} L"
                    )

                    st.rerun()

            else:

                col1.button(
                    f"No Watering Available – {z['zone']}",
                    disabled=True,
                    key=f"disabled_{i}"
                )

            col2.metric(
                "Current Tank",
                f"{st.session_state.tank:.1f} L"
            )

            st.caption(
                "The moisture increase is a simplified simulation, "
                "not a calibrated soil-water model."
            )

# =========================================================
# 11. GROQ AI GARDENING ASSISTANT
# =========================================================

elif page == "AI Gardening Assistant":

    st.subheader("🤖 SmartRoof AI Gardening Assistant")

    st.write(
        "Ask questions about vegetable cultivation, irrigation, "
        "climate-smart agriculture, composting, and water conservation."
    )

    for msg in st.session_state.chat:

        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    question = st.chat_input(
        "Ask about rooftop vegetable gardening..."
    )

    if question:

        st.session_state.chat.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):

            if not groq_key:

                answer = (
                    "Please add your Groq API key in the left sidebar "
                    "or configure GROQ_API_KEY in Streamlit Secrets. "
                    "The rest of the application works without the AI assistant."
                )

                st.info(answer)

            else:

                try:

                    garden_context = "\n".join(
                        f"{z['zone']}: {z['crop']}, "
                        f"soil moisture {z['moisture']}%, "
                        f"temperature {z['temperature']} C, "
                        f"humidity {z['humidity']}%, "
                        f"rain probability {z['rain']}%"
                        for z in st.session_state.zones
                    )

                    client = Groq(api_key=groq_key)

                    response = client.chat.completions.create(
                        model=model,
                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    "You are SmartRoof AI, a rooftop vegetable "
                                    "gardening assistant. Give practical, concise "
                                    "and climate-smart advice. Sensor readings "
                                    "are simulated. Never claim to operate real "
                                    "hardware. Explain when recommendations "
                                    "require local agronomic validation."
                                )
                            },
                            {
                                "role": "user",
                                "content": (
                                    f"Current simulated garden data:\n"
                                    f"{garden_context}\n\n"
                                    f"Question: {question}"
                                )
                            }
                        ],
                        temperature=0.5,
                        max_tokens=700
                    )

                    answer = (
                        response.choices[0].message.content
                        or "No response returned."
                    )

                    st.markdown(answer)

                except Exception as e:

                    answer = (
                        f"Groq API request failed: {str(e)}. "
                        "Check your API key, model availability, "
                        "internet connection, and account limits."
                    )

                    st.error(answer)

        st.session_state.chat.append({
            "role": "assistant",
            "content": answer
        })

# =========================================================
# 12. SUSTAINABILITY DASHBOARD
# =========================================================

elif page == "Sustainability":

    st.subheader("🌍 Climate Change and Sustainability")

    total_used = sum(
        x["litres"] for x in st.session_state.history
    )

    active_area = sum(
        z["area"]
        for z in st.session_state.zones
        if z["enabled"]
    )

    m1, m2, m3 = st.columns(3)

    m1.metric(
        "Simulated Water Applied",
        f"{total_used:.1f} L"
    )

    m2.metric(
        "Active Garden Area",
        f"{active_area:.1f} m²"
    )

    m3.metric(
        "Irrigation Events",
        len(st.session_state.history)
    )

    practices = [
        (
            "💧 Water Conservation",
            "Use drip irrigation, mulch, check leaks, and irrigate "
            "according to soil moisture rather than a fixed schedule."
        ),
        (
            "🌧️ Rainwater Harvesting",
            "Collect rooftop rainwater where safe and lawful. "
            "Use covered storage and appropriate filtration."
        ),
        (
            "🌡️ Rooftop Heat Mitigation",
            "Use suitable shade nets, mulch containers, and "
            "protect plant roots from excessive heat."
        ),
        (
            "♻️ Organic Composting",
            "Compost suitable kitchen and garden waste to "
            "improve growing media and recycle organic matter."
        ),
        (
            "🐝 Biodiversity",
            "Grow locally suitable flowering plants to support "
            "pollinators and beneficial insects."
        ),
        (
            "🥬 Urban Food Resilience",
            "Grow seasonal vegetables locally to improve access "
            "to fresh food and build household growing skills."
        ),
        (
            "☀️ Solar Irrigation",
            "Future solar-powered pumps could reduce grid electricity "
            "consumption. Measure actual energy use before claiming benefits."
        )
    ]

    for title, description in practices:

        with st.expander(title):
            st.write(description)

    st.info(
        "Environmental impact must be measured during a real pilot. "
        "Record actual water use, crop survival, harvest weight, "
        "compost mass, and electricity consumption. "
        "This demo does not claim verified environmental savings."
    )

# =========================================================
# 13. ANALYTICS AND REPORTING
# =========================================================

elif page == "Analytics":

    st.subheader("📊 Irrigation Analytics and Reports")

    if not st.session_state.history:

        st.info(
            "No irrigation records yet. Run a virtual watering cycle "
            "to generate analytics."
        )

    else:

        df = pd.DataFrame(
            st.session_state.history
        )

        df["time"] = pd.to_datetime(df["time"])

        c1, c2 = st.columns(2)

        with c1:

            st.markdown(
                "**Simulated Water Applied by Zone (Litres)**"
            )

            water_chart = (
                df.groupby("zone")["litres"].sum()
            )

            st.bar_chart(water_chart)

        with c2:

            st.markdown(
                "**Soil Moisture After Irrigation (%)**"
            )

            moisture_chart = df.pivot_table(
                index="time",
                columns="zone",
                values="moisture_after",
                aggfunc="last"
            ).sort_index()

            st.line_chart(moisture_chart)

        st.subheader("Irrigation History")

        st.dataframe(
            df,
            use_container_width=True
        )

        csv = df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "Download Irrigation History (CSV)",
            csv,
            file_name="smartroof_irrigation_history.csv",
            mime="text/csv"
        )

# =========================================================
# 14. FOOTER
# =========================================================

st.divider()

st.caption(
    "SmartRoof AI | Software-only hackathon MVP | "
    "Simulated sensors and virtual irrigation | "
    "Crop thresholds require agronomic validation."
)

   


   
     

        
          
            
                 
  

