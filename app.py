import streamlit as st
import pandas as pd

# Page Config
st.set_page_config(
    page_title="Highland Yield — Revenue Audit & ROI Simulator",
    page_icon="📊",
    layout="wide"
)

# Case-Insensitive Master Mapper (Airbnb, Booking.com, and Hotel PMS)
GLOBAL_COLUMN_MAP = {
    "confirmation code": "Booking_ID",
    "book number": "Booking_ID",
    "booking number": "Booking_ID",
    "res_id": "Booking_ID",
    "reservation number": "Booking_ID",
    "start date": "Check_In",
    "check-in": "Check_In",
    "checkin": "Check_In",
    "check-in date": "Check_In",
    "arrival_date": "Check_In",
    "arrival": "Check_In",
    "end date": "Check_Out",
    "check-out": "Check_Out",
    "checkout": "Check_Out",
    "check-out date": "Check_Out",
    "departure_date": "Check_Out",
    "departure": "Check_Out",
    "status": "Status",
    "reservation status": "Status",
    "source": "Channel",
    "booking source": "Channel",
    "gross earnings": "Gross_Revenue",
    "earnings": "Gross_Revenue",
    "price": "Gross_Revenue",
    "total_room_revenue": "Gross_Revenue",
    "room revenue": "Gross_Revenue",
    "service fee": "OTA_Commission",
    "commission amount": "OTA_Commission",
    "channel_fee": "OTA_Commission",
    "commission": "OTA_Commission",
    "cleaning fee": "Cleaning_Fee",
    "cleaning_fee": "Cleaning_Fee"
}

def clean_currency(series):
    return (
        series.astype(str)
        .str.replace(r"[^\d.-]", "", regex=True)
        .replace("", "0")
        .astype(float)
    )

def process_upload(uploaded_file, source):
    df = pd.read_csv(uploaded_file)

    renamed_cols = {}
    for col in df.columns:
        clean_key = col.strip().lower()
        if clean_key in GLOBAL_COLUMN_MAP:
            renamed_cols[col] = GLOBAL_COLUMN_MAP[clean_key]
    df = df.rename(columns=renamed_cols)

    required = ["Booking_ID", "Check_In", "Check_Out", "Gross_Revenue"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing {missing}. Found columns in file: {list(df.columns)}")

    if "Channel" not in df.columns:
        df["Channel"] = source
    for col, default_val in [("OTA_Commission", 0.0), ("Cleaning_Fee", 0.0), ("Status", "Confirmed")]:
        if col not in df.columns:
            df[col] = default_val

    df["Check_In"] = pd.to_datetime(df["Check_In"], errors="coerce")
    df["Check_Out"] = pd.to_datetime(df["Check_Out"], errors="coerce")
    df = df.dropna(subset=["Check_In", "Check_Out"])
    df["Nights"] = (df["Check_Out"] - df["Check_In"]).dt.days
    df = df[df["Nights"] > 0]

    df["Gross_Revenue"] = clean_currency(df["Gross_Revenue"])
    df["OTA_Commission"] = clean_currency(df["OTA_Commission"])
    df["Cleaning_Fee"] = clean_currency(df["Cleaning_Fee"])

    is_completed = ~df["Status"].astype(str).str.lower().str.contains("cancel|no-show|no show", na=False)
    df["Realized_Nights"] = df["Nights"].where(is_completed, 0)
    df["Realized_Gross"] = df["Gross_Revenue"].where(is_completed, 0.0)
    df["Net_Revenue"] = (df["Gross_Revenue"] - df["OTA_Commission"] - df["Cleaning_Fee"]).where(is_completed, 0.0)
    return df, is_completed

# --- HEADER ---
st.title("📊 Highland Yield & Hospitality Advisory")
st.subheader("Live Property Revenue Leak Audit, Dynamic Pricing & Owner ROI Simulator")
st.markdown("Upload a raw booking export from **Airbnb**, **Booking.com**, or a **Hotel PMS** to uncover hidden OTA commission drag and model net owner profit after advisory fees.")

# --- SIDEBAR CONTROLS ---
st.sidebar.header("1. Upload Property Data")
source_type = st.sidebar.selectbox("Export Source Format", ["Airbnb", "Booking", "PMS"])
uploaded_file = st.sidebar.file_uploader("Upload Raw Booking CSV", type=["csv"])

st.sidebar.divider()
st.sidebar.header("2. Yield Optimization Levers")
adr_lift_pct = st.sidebar.slider("Dynamic Pricing ADR Lift (%)", min_value=0, max_value=35, value=12, step=1)
occ_lift_pct = st.sidebar.slider("Off-Peak Occupancy Boost (%)", min_value=0, max_value=25, value=8, step=1)
direct_shift_pct = st.sidebar.slider("OTA-to-Direct Booking Shift (%)", min_value=0, max_value=50, value=20, step=5)

st.sidebar.divider()
st.sidebar.header("3. Advisory & Co-Hosting Fee Model")
engagement_model = st.sidebar.radio(
    "Select Engagement Tier",
    ["Airbnb Co-Hosting (% of Net Payout)", "Hotel Revenue Advisory (Retainer + Uplift %)"]
)

if engagement_model == "Airbnb Co-Hosting (% of Net Payout)":
    cohost_fee_pct = st.sidebar.slider("Co-Hosting Management Fee (%)", min_value=10, max_value=25, value=15, step=1)
    monthly_retainer = 0
    uplift_share_pct = 0
else:
    monthly_retainer = st.sidebar.number_input("Monthly Retainer (KES)", min_value=0, max_value=250000, value=35000, step=5000)
    months_in_period = st.sidebar.number_input("Months in Uploaded Dataset", min_value=1, max_value=12, value=1, step=1)
    uplift_share_pct = st.sidebar.slider("Performance Share on New Net Gain (%)", min_value=0, max_value=25, value=10, step=1)

# --- MAIN APP LOGIC ---
if uploaded_file is not None:
    try:
        df, is_completed = process_upload(uploaded_file, source_type)

        # Baseline KPIs
        total_gross = df["Realized_Gross"].sum()
        total_ota_fees = df.loc[is_completed, "OTA_Commission"].sum()
        total_net = df["Net_Revenue"].sum()
        realized_nights = df["Realized_Nights"].sum()
        avg_adr = (total_gross / realized_nights) if realized_nights > 0 else 0
        cancel_rate = ((~is_completed).sum() / len(df) * 100) if len(df) > 0 else 0

        # Section 1: Current Baseline Audit
        st.markdown("### 🔍 Step 1: Current Revenue & Commission Leak Audit")
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Realized Gross (KES)", f"{total_gross:,.0f}")
        c2.metric("OTA Commissions Paid", f"{total_ota_fees:,.0f}", delta=f"-{(total_ota_fees/total_gross*100 if total_gross else 0):.1f}% drag", delta_color="inverse")
        c3.metric("Current Owner Net", f"{total_net:,.0f}")
        c4.metric("Weighted ADR (KES)", f"{avg_adr:,.0f}")
        c5.metric("Cancellation Rate", f"{cancel_rate:.1f}%")

        st.divider()

        # Section 2: Interactive Optimization Simulation
        st.markdown("### 🚀 Step 2: Projected Yield Upside (Before Advisory Fee)")
        projected_nights = realized_nights * (1 + occ_lift_pct / 100)
        projected_adr = avg_adr * (1 + adr_lift_pct / 100)
        projected_gross = projected_nights * projected_adr

        fee_rate = (total_ota_fees / total_gross) if total_gross > 0 else 0.15
        projected_ota_fees = projected_gross * fee_rate * (1 - direct_shift_pct / 100)
        cleaning_total = df.loc[is_completed, "Cleaning_Fee"].sum()
        projected_net_before_fee = projected_gross - projected_ota_fees - cleaning_total
        gross_uplift_gain = projected_net_before_fee - total_net

        s1, s2, s3 = st.columns(3)
        s1.metric("Projected Gross Revenue (KES)", f"{projected_gross:,.0f}", delta=f"+{(projected_gross - total_gross):,.0f} KES")
        s2.metric("Projected OTA Fees (KES)", f"{projected_ota_fees:,.0f}", delta=f"{(projected_ota_fees - total_ota_fees):,.0f} KES", delta_color="inverse")
        s3.metric("Projected Property Net (KES)", f"{projected_net_before_fee:,.0f}", delta=f"+{gross_uplift_gain:,.0f} KES Total Uplift")

        st.divider()

        # Section 3: Consultant Fee & Owner ROI Breakdown
        st.markdown("### 🤝 Step 3: Highland Yield Fee & Net Owner ROI Breakdown")

        if engagement_model == "Airbnb Co-Hosting (% of Net Payout)":
            highland_fee = projected_net_before_fee * (cohost_fee_pct / 100)
            fee_note = f"{cohost_fee_pct}% of Property Net Payout"
        else:
            retainer_total = monthly_retainer * months_in_period
            perf_bonus = max(0.0, gross_uplift_gain) * (uplift_share_pct / 100)
            highland_fee = retainer_total + perf_bonus
            fee_note = f"KES {retainer_total:,.0f} Retainer + {uplift_share_pct}% Uplift Share"

        owner_take_home = projected_net_before_fee - highland_fee
        net_owner_gain_after_fee = owner_take_home - total_net
        roi_multiple = (gross_uplift_gain / highland_fee) if highland_fee > 0 else 0.0

        r1, r2, r3, r4 = st.columns(4)
        r1.metric("Highland Yield Fee (KES)", f"{highland_fee:,.0f}", delta=fee_note, delta_color="off")
        r2.metric("Final Owner Take-Home (KES)", f"{owner_take_home:,.0f}")
        r3.metric("Extra Owner Profit After Fee", f"{net_owner_gain_after_fee:+,.0f} KES", delta="Pure net gain vs. DIY")
        r4.metric("Advisory ROI Multiple", f"{roi_multiple:.1f}x", delta="Value generated per KES 1 fee", delta_color="off")

        if net_owner_gain_after_fee > 0:
            st.success(
                f"**Self-Funding Pitch Summary:** Even after paying **KES {highland_fee:,.0f}** in advisory/co-hosting fees, "
                f"the property owner walks away with **KES {net_owner_gain_after_fee:,.0f} MORE** net cash than managing it alone ({roi_multiple:.1f}x return on fee)."
            )
        else:
            st.warning(
                "At the current conservative uplift sliders, the advisory fee exceeds the new revenue lift. Increase ADR/Occupancy lift or shift more bookings to Direct to demonstrate positive net ROI."
            )

        # Side-by-Side Visual Comparison
        st.markdown("#### Financial Breakdown: DIY Baseline vs. Highland Yield Partnership")
        chart_df = pd.DataFrame({
            "Scenario": ["1. Current DIY Baseline", "2. Highland Yield Partnership"],
            "Owner Final Take-Home (KES)": [total_net, owner_take_home],
            "Highland Yield Fee (KES)": [0.0, highland_fee],
            "OTA Commissions Lost (KES)": [total_ota_fees, projected_ota_fees]
        }).set_index("Scenario")
        st.bar_chart(chart_df)

                # Clean Data Preview
        with st.expander("View Cleaned & Anonymized Booking Ledger"):
            st.dataframe(df[["Booking_ID", "Check_In", "Nights", "Channel", "Status", "Realized_Gross", "OTA_Commission", "Net_Revenue"]])

    except Exception as e:
        st.error(f"Could not process file. Details: {e}")
else:
    st.info("👈 Upload a CSV file (**Airbnb**, **Booking**, or **PMS**) in the left sidebar to launch the live audit & ROI simulator.")

