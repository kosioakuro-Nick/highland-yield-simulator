import streamlit as st
import pandas as pd

# Page Config
st.set_page_config(
    page_title="Highland Yield — Revenue Audit & Pricing Simulator",
    page_icon="📊",
    layout="wide"
)

# Case-Insensitive Master Mapper (Handles Airbnb, Booking.com, and Hotel PMS automatically)
GLOBAL_COLUMN_MAP = {
    # Booking IDs
    "confirmation code": "Booking_ID",
    "book number": "Booking_ID",
    "booking number": "Booking_ID",
    "res_id": "Booking_ID",
    "reservation number": "Booking_ID",
    # Check-In Dates
    "start date": "Check_In",
    "check-in": "Check_In",
    "checkin": "Check_In",
    "check-in date": "Check_In",
    "arrival_date": "Check_In",
    "arrival": "Check_In",
    # Check-Out Dates
    "end date": "Check_Out",
    "check-out": "Check_Out",
    "checkout": "Check_Out",
    "check-out date": "Check_Out",
    "departure_date": "Check_Out",
    "departure": "Check_Out",
    # Status & Channel
    "status": "Status",
    "reservation status": "Status",
    "source": "Channel",
    "booking source": "Channel",
    # Revenue & Fees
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
    "cleaning_fee": "Cleaning_Fee",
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

    # Match headers regardless of uppercase/lowercase or extra spaces
    renamed_cols = {}
    for col in df.columns:
        clean_key = col.strip().lower()
        if clean_key in GLOBAL_COLUMN_MAP:
            renamed_cols[col] = GLOBAL_COLUMN_MAP[clean_key]
    df = df.rename(columns=renamed_cols)

    # Validate required columns and show actual headers if missing
    required = ["Booking_ID", "Check_In", "Check_Out", "Gross_Revenue"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(
            f"Missing {missing}. Found columns in file: {list(df.columns)}"
        )

    if "Channel" not in df.columns:
        df["Channel"] = source
    for col, default_val in [
        ("OTA_Commission", 0.0),
        ("Cleaning_Fee", 0.0),
        ("Status", "Confirmed"),
    ]:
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

    is_completed = (
        ~df["Status"]
        .astype(str)
        .str.lower()
        .str.contains("cancel|no-show|no show", na=False)
    )
    df["Realized_Nights"] = df["Nights"].where(is_completed, 0)
    df["Realized_Gross"] = df["Gross_Revenue"].where(is_completed, 0.0)
    df["Net_Revenue"] = (
        df["Gross_Revenue"] - df["OTA_Commission"] - df["Cleaning_Fee"]
    ).where(is_completed, 0.0)
    return df, is_completed

# --- HEADER ---
st.title("📊 Highland Yield & Hospitality Advisory")
st.subheader("Live Property Revenue Leak Audit & Dynamic Pricing Simulator")
st.markdown("Upload a raw booking export from **Airbnb**, **Booking.com**, or a **Hotel PMS** to uncover hidden OTA commission drag and model revenue optimization upside.")

# --- SIDEBAR CONTROLS ---
st.sidebar.header("1. Upload Property Data")
source_type = st.sidebar.selectbox("Export Source Format", ["Airbnb", "Booking", "PMS"])
uploaded_file = st.sidebar.file_uploader("Upload Raw Booking CSV", type=["csv"])

st.sidebar.divider()
st.sidebar.header("2. Optimization Simulator")
adr_lift_pct = st.sidebar.slider("Dynamic Pricing ADR Lift (%)", min_value=0, max_value=35, value=12, step=1)
occ_lift_pct = st.sidebar.slider("Off-Peak Occupancy Boost (%)", min_value=0, max_value=25, value=8, step=1)
direct_shift_pct = st.sidebar.slider("OTA-to-Direct Booking Shift (%)", min_value=0, max_value=50, value=20, step=5)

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
        c3.metric("Current Net Payout", f"{total_net:,.0f}")
        c4.metric("Weighted ADR (KES)", f"{avg_adr:,.0f}")
        c5.metric("Cancellation Rate", f"{cancel_rate:.1f}%")

        st.divider()

        # Section 2: Interactive Optimization Simulation
        st.markdown("### 🚀 Step 2: Projected Yield Upside (With Dynamic Pricing & Direct Channel Strategy)")
        
        # Calculate Projected Gains
        projected_nights = realized_nights * (1 + occ_lift_pct / 100)
        projected_adr = avg_adr * (1 + adr_lift_pct / 100)
        projected_gross = projected_nights * projected_adr
        
        # Commission savings from shifting OTA bookings to direct + scaled fees on new volume
        fee_rate = (total_ota_fees / total_gross) if total_gross > 0 else 0.15
        projected_ota_fees = projected_gross * fee_rate * (1 - direct_shift_pct / 100)
        cleaning_total = df.loc[is_completed, "Cleaning_Fee"].sum()
        projected_net = projected_gross - projected_ota_fees - cleaning_total
        net_gain = projected_net - total_net

        s1, s2, s3 = st.columns(3)
        s1.metric("Projected Gross Revenue (KES)", f"{projected_gross:,.0f}", delta=f"+{(projected_gross - total_gross):,.0f} KES")
        s2.metric("Projected OTA Fees (KES)", f"{projected_ota_fees:,.0f}", delta=f"{(projected_ota_fees - total_ota_fees):,.0f} KES", delta_color="inverse")
        s3.metric("Projected Net Payout (KES)", f"{projected_net:,.0f}", delta=f"+{net_gain:,.0f} KES Net Gain")

        # Side-by-Side Comparison Chart
        st.markdown("#### Baseline vs. Optimized Net Payout Comparison")
        chart_df = pd.DataFrame({
            "Scenario": ["Current Baseline", "Highland Yield Optimized"],
            "Owner Net Payout (KES)": [total_net, projected_net],
            "OTA Commissions Lost (KES)": [total_ota_fees, projected_ota_fees]
        }).set_index("Scenario")
        st.bar_chart(chart_df)

        # Clean Data Preview
        with st.expander("View Cleaned & Anonymized Booking Ledger"):
            st.dataframe(df[["Booking_ID", "Check_In", "Nights", "Channel", "Status", "Realized_Gross", "OTA_Commission", "Net_Revenue"]])

    except Exception as e:
        st.error(f"Could not process file. Ensure the selected source format matches the CSV headers. Details: {e}")
else:
    st.info("👈 Select the export platform (**Airbnb**, **Booking**, or **PMS**) and upload a CSV file in the left sidebar to launch the live audit.")
