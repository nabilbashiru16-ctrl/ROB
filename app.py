import json
import math
import uuid
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


# ------------------------------------------------------------
# TEAM-ROB | Robotics Kit & Repair Studio
# Career Venture Lab ROB package + AP Calculus adapter
# Stage 1: inputs, operations, finance, calculus, ledger, save/load
# ------------------------------------------------------------

st.set_page_config(
    page_title="TEAM-ROB | Robotics Kit & Repair Studio",
    page_icon="🤖",
    layout="wide",
)

TEAM_ID = "TEAM-ROB"
PATHWAY_ID = "ROB"
SNAPSHOT_ID = "TEAM-ROB-2027-01-001"


def money(value):
    """Round currency to cents using Decimal."""
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def default_state():
    return {
        "team_id": TEAM_ID,
        "course": "AP Calculus",
        "pathway_id": PATHWAY_ID,
        "snapshot_id": SNAPSHOT_ID,
        "state_version": 1,
        "simulation_date": "2027-01-01",
        "base_period": "2027-01",
        "currency": "USD",
        "approval_status": "pending_teacher_review",
        "inputs": {
            "price": 120.0,
            "D0": 40,
            "p0": 120.0,
            "staff_hours": 90.0,
            "hours_per_unit": 3.0,
            "opening_stock_units": 100,
            "component_unit_cost": 30.0,
            "restock_units": 0,
            "defect_rate": 0.0,
            "workspace": 250.0,
            "software": 100.0,
            "equipment_maintenance": 150.0,
            "administration": 100.0,
            "assembly_labor": 20.0,
            "packaging": 10.0,
            "warranty_consumables": 5.0,
            "marketing_cost": 0.0,
            "refund_amount": 0.0,
            "interest": 0.0,
            "principal": 0.0,
            "additional_capex": 0.0,
            "new_owner_cash": 0.0,
            "loan_cash": 0.0,
            "fixed_override_capacity": None,
        },
        "funding": {
            "owner_contribution": 12000.0,
            "equipment_assets": 4000.0,
            "pre_opening_expense": 0.0,
            "opening_inventory_value": 3000.0,
            "opening_cash": 5000.0,
            "loan_principal": 0.0,
            "retained_earnings": 0.0,
        },
        "ledger": [],
        "decisions": [],
        "campaigns": [],
        "last_result": None,
    }


def validate_snapshot(snapshot):
    errors = []
    if snapshot.get("team_id") != TEAM_ID:
        errors.append(f"Team ID mismatch: expected {TEAM_ID}.")
    if snapshot.get("pathway_id") != PATHWAY_ID:
        errors.append("Pathway ID must be ROB.")
    if snapshot.get("course") != "AP Calculus":
        errors.append("Course must be AP Calculus.")
    if not isinstance(snapshot.get("state_version"), int):
        errors.append("state_version must be an integer.")
    if not isinstance(snapshot.get("ledger"), list):
        errors.append("ledger must be a list.")
    if not isinstance(snapshot.get("inputs"), dict):
        errors.append("inputs must be an object.")
    return errors


def calculate_month(inputs, opening_cash, opening_stock, period, run_id=None):
    price = float(inputs["price"])
    requested = max(0, int(inputs["D0"]))
    staff_hours = max(0.0, float(inputs["staff_hours"]))
    hours_per_unit = float(inputs["hours_per_unit"])
    if hours_per_unit <= 0:
        raise ValueError("Hours per unit must be greater than zero.")

    derived_capacity = math.floor(staff_hours / hours_per_unit)
    override = inputs.get("fixed_override_capacity")
    capacity = max(0, int(override)) if override is not None else derived_capacity

    restock = max(0, int(inputs["restock_units"]))
    available_stock = max(0, int(opening_stock)) + restock
    attempted = min(requested, capacity, available_stock)
    defect_rate = min(1.0, max(0.0, float(inputs["defect_rate"])))
    failed = math.floor(attempted * defect_rate)
    sold = attempted - failed
    ending_stock = available_stock - attempted

    component_cost = float(inputs["component_unit_cost"])
    assembly = float(inputs["assembly_labor"])
    packaging = float(inputs["packaging"])
    warranty = float(inputs["warranty_consumables"])
    variable_per_attempt = component_cost + assembly + packaging + warranty

    revenue = price * sold
    component_expense = attempted * component_cost
    noncomponent_variable_expense = attempted * (assembly + packaging + warranty)
    variable_expense = component_expense + noncomponent_variable_expense

    fixed_expense = sum(
        float(inputs[key])
        for key in ("workspace", "software", "equipment_maintenance", "administration")
    )
    marketing = max(0.0, float(inputs["marketing_cost"]))
    refunds = max(0.0, float(inputs["refund_amount"]))
    interest = max(0.0, float(inputs["interest"]))
    principal = max(0.0, float(inputs["principal"]))
    capex = max(0.0, float(inputs["additional_capex"]))
    new_owner_cash = max(0.0, float(inputs["new_owner_cash"]))
    loan_cash = max(0.0, float(inputs["loan_cash"]))

    net_revenue = revenue - refunds
    operating_profit = net_revenue - variable_expense - fixed_expense - marketing
    net_profit = operating_profit - interest

    # Component purchases affect cash when restocked; component expense is
    # recognized as kits are attempted. This prevents paying for components twice.
    restock_cash = restock * component_cost
    ending_cash = (
        float(opening_cash)
        + revenue
        - refunds
        - noncomponent_variable_expense
        - fixed_expense
        - marketing
        - restock_cash
        - interest
        - principal
        - capex
        + new_owner_cash
        + loan_cash
    )

    return {
        "run_id": run_id or str(uuid.uuid4()),
        "period": period,
        "opening_cash": money(opening_cash),
        "opening_stock_units": int(opening_stock),
        "requested": requested,
        "capacity": capacity,
        "derived_capacity": derived_capacity,
        "restock_units": restock,
        "attempted": attempted,
        "failed": failed,
        "sold": sold,
        "unserved_demand": max(0, requested - attempted),
        "ending_stock_units": ending_stock,
        "stock_value": money(ending_stock * component_cost),
        "revenue": money(revenue),
        "refunds": money(refunds),
        "net_revenue": money(net_revenue),
        "component_expense": money(component_expense),
        "noncomponent_variable_expense": money(noncomponent_variable_expense),
        "variable_expense": money(variable_expense),
        "fixed_expense": money(fixed_expense),
        "marketing_expense": money(marketing),
        "operating_profit": money(operating_profit),
        "interest": money(interest),
        "net_profit": money(net_profit),
        "restock_cash": money(restock_cash),
        "principal_paid": money(principal),
        "capex_cash": money(capex),
        "new_owner_cash": money(new_owner_cash),
        "loan_cash": money(loan_cash),
        "ending_cash": money(ending_cash),
        "build_hours": money(attempted * hours_per_unit),
        "defect_rate": defect_rate,
        "variable_cost_per_attempt": money(variable_per_attempt),
    }


def calculus_model(inputs):
    D0 = float(inputs["D0"])
    p0 = float(inputs["p0"])
    v = (
        float(inputs["component_unit_cost"])
        + float(inputs["assembly_labor"])
        + float(inputs["packaging"])
        + float(inputs["warranty_consumables"])
    )
    F = (
        float(inputs["workspace"])
        + float(inputs["software"])
        + float(inputs["equipment_maintenance"])
        + float(inputs["administration"])
        + float(inputs["marketing_cost"])
    )
    capacity = math.floor(float(inputs["staff_hours"]) / float(inputs["hours_per_unit"]))
    a = 2 * D0
    b = D0 / p0 if p0 > 0 else 0.0

    def demand(p):
        return max(0.0, a - b * p)

    def constrained_sales(p):
        return min(float(capacity), demand(p))

    def profit(p):
        return (p - v) * constrained_sales(p) - F

    p_min, p_max = 0.0, 2 * p0
    candidates = [p_min, p_max]
    if b > 0:
        unconstrained_critical = (a + b * v) / (2 * b)
        if p_min <= unconstrained_critical <= p_max:
            candidates.append(unconstrained_critical)
        corner = (a - capacity) / b
        if p_min <= corner <= p_max:
            candidates.append(corner)

    # Evaluate candidates and select the highest continuous constrained profit.
    candidate_rows = []
    for p in sorted(set(candidates)):
        candidate_rows.append({
            "Price": p,
            "Demand estimate": demand(p),
            "Constrained sales": constrained_sales(p),
            "Continuous profit": profit(p),
        })
    best = max(candidate_rows, key=lambda row: row["Continuous profit"])

    prices = np.linspace(p_min, p_max, 250)
    q_values = [demand(p) for p in prices]
    sales_values = [constrained_sales(p) for p in prices]
    profit_values = [profit(p) for p in prices]
    derivative_values = []
    corner = (a - capacity) / b if b > 0 else None
    for p in prices:
        if p < (corner if corner is not None else -1):
            derivative_values.append(0.0)
        else:
            derivative_values.append(a + b * v - 2 * b * p)

    return {
        "D0": D0, "p0": p0, "v": v, "F": F, "capacity": capacity,
        "a": a, "b": b, "corner": corner, "best": best,
        "candidates": pd.DataFrame(candidate_rows),
        "prices": prices, "demand": q_values, "sales": sales_values,
        "profit": profit_values, "derivative": derivative_values,
    }


if "business_state" not in st.session_state:
    st.session_state.business_state = default_state()

state = st.session_state.business_state
inputs = state["inputs"]

st.title("🤖 Robotics Kit & Repair Studio")
st.caption("TEAM-ROB · Career Venture Lab · Robotics pathway · AP Calculus")
st.info(
    "Fictional educational simulation. The starting values are handbook teaching defaults. "
    "Teacher approval is still pending; no real sales, payments, or customers are involved."
)

with st.sidebar:
    st.header("Business controls")
    st.write(f"**Team:** {state['team_id']}")
    st.write(f"**Pathway:** {state['pathway_id']}")
    st.write(f"**Course:** {state['course']}")
    st.write(f"**Snapshot:** {state['snapshot_id']}")
    st.write(f"**Version:** {state['state_version']}")
    st.write(f"**Approval:** {state['approval_status']}")
    page = st.radio(
        "Navigate",
        [
            "Overview",
            "Business Inputs",
            "Operations & Inventory",
            "Finance",
            "AP Calculus",
            "Ledger & Save/Load",
        ],
    )

# Header metrics use the most recent recorded month, or opening values.
latest = state["last_result"]
cash_display = latest["ending_cash"] if latest else state["funding"]["opening_cash"]
stock_display = latest["ending_stock_units"] if latest else inputs["opening_stock_units"]
capacity_display = math.floor(inputs["staff_hours"] / inputs["hours_per_unit"])

m1, m2, m3, m4 = st.columns(4)
m1.metric("Cash balance", f"${cash_display:,.2f}")
m2.metric("Inventory", f"{stock_display:,} kits")
m3.metric("Monthly capacity", f"{capacity_display:,} kits")
m4.metric("Kit price", f"${inputs['price']:,.2f}")

if page == "Overview":
    st.subheader("Business overview")
    st.write(
        "The studio sells an introductory robotics kit. Sensor upgrades and repair services "
        "are planned offerings and are not yet included in the operating ledger."
    )
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Business profile")
        st.write("- **Primary product:** Introductory Robotics Kit")
        st.write("- **Target customers:** Students, schools, and robotics clubs")
        st.write("- **Base price:** $120")
        st.write("- **Baseline demand:** 40 kits/month")
        st.write("- **Production limit:** 30 kits/month")
    with c2:
        st.markdown("#### Opening funding")
        funding = state["funding"]
        st.dataframe(
            pd.DataFrame([
                ["Owner contribution", funding["owner_contribution"]],
                ["Equipment assets", funding["equipment_assets"]],
                ["Opening inventory", funding["opening_inventory_value"]],
                ["Opening cash", funding["opening_cash"]],
            ], columns=["Item", "USD"]),
            hide_index=True,
            use_container_width=True,
        )
    if latest:
        st.markdown("#### Latest simulated period")
        st.json(latest)
    else:
        st.warning("No monthly transaction has been simulated yet. Go to Operations & Inventory to run the first month.")

elif page == "Business Inputs":
    st.subheader("Business inputs")
    st.caption("Changes apply to the next simulated month. They do not rewrite prior ledger entries.")

    with st.form("business_inputs_form"):
        c1, c2, c3 = st.columns(3)
        with c1:
            price = st.number_input("Kit selling price ($)", min_value=0.01, value=float(inputs["price"]), step=1.0)
            demand = st.number_input("Requested demand (kits/month)", min_value=0, value=int(inputs["D0"]), step=1)
            p0 = st.number_input("Base reference price p0 ($)", min_value=0.01, value=float(inputs["p0"]), step=1.0)
            staff_hours = st.number_input("Productive staff hours/month", min_value=0.0, value=float(inputs["staff_hours"]), step=1.0)
        with c2:
            hours_per_unit = st.number_input("Assembly hours per kit", min_value=0.01, value=float(inputs["hours_per_unit"]), step=0.25)
            opening_stock = st.number_input("Opening stock (kits)", min_value=0, value=int(inputs["opening_stock_units"]), step=1)
            component_cost = st.number_input("Component cost per kit ($)", min_value=0.0, value=float(inputs["component_unit_cost"]), step=1.0)
            restock = st.number_input("Restock units this month", min_value=0, value=int(inputs["restock_units"]), step=1)
        with c3:
            defect = st.slider("Defect rate", min_value=0.0, max_value=1.0, value=float(inputs["defect_rate"]), step=0.01, format="%.0f%%")
            assembly = st.number_input("Assembly labor per attempted kit ($)", min_value=0.0, value=float(inputs["assembly_labor"]), step=1.0)
            packaging = st.number_input("Packaging per attempted kit ($)", min_value=0.0, value=float(inputs["packaging"]), step=1.0)
            warranty = st.number_input("Warranty consumables per attempted kit ($)", min_value=0.0, value=float(inputs["warranty_consumables"]), step=1.0)

        st.markdown("#### Monthly fixed expenses")
        f1, f2, f3, f4 = st.columns(4)
        with f1:
            workspace = st.number_input("Workspace ($)", min_value=0.0, value=float(inputs["workspace"]), step=10.0)
        with f2:
            software = st.number_input("Software ($)", min_value=0.0, value=float(inputs["software"]), step=10.0)
        with f3:
            maintenance = st.number_input("Maintenance ($)", min_value=0.0, value=float(inputs["equipment_maintenance"]), step=10.0)
        with f4:
            admin = st.number_input("Administration ($)", min_value=0.0, value=float(inputs["administration"]), step=10.0)

        st.markdown("#### Other monthly cash / finance assumptions")
        o1, o2, o3 = st.columns(3)
        with o1:
            marketing = st.number_input("Marketing campaign cost ($)", min_value=0.0, value=float(inputs["marketing_cost"]), step=10.0)
            refunds = st.number_input("Refunds ($)", min_value=0.0, value=float(inputs["refund_amount"]), step=1.0)
        with o2:
            interest = st.number_input("Interest expense ($)", min_value=0.0, value=float(inputs["interest"]), step=1.0)
            principal = st.number_input("Loan principal paid ($)", min_value=0.0, value=float(inputs["principal"]), step=1.0)
        with o3:
            capex = st.number_input("Additional equipment purchases ($)", min_value=0.0, value=float(inputs["additional_capex"]), step=10.0)
            owner_cash = st.number_input("Additional owner cash ($)", min_value=0.0, value=float(inputs["new_owner_cash"]), step=10.0)
            loan_cash = st.number_input("New loan proceeds ($)", min_value=0.0, value=float(inputs["loan_cash"]), step=10.0)

        submitted = st.form_submit_button("Save business inputs", type="primary")
        if submitted:
            if hours_per_unit <= 0 or p0 <= 0:
                st.error("Hours per kit and reference price must be greater than zero.")
            else:
                inputs.update({
                    "price": price, "D0": demand, "p0": p0,
                    "staff_hours": staff_hours, "hours_per_unit": hours_per_unit,
                    "opening_stock_units": opening_stock, "component_unit_cost": component_cost,
                    "restock_units": restock, "defect_rate": defect,
                    "assembly_labor": assembly, "packaging": packaging,
                    "warranty_consumables": warranty, "workspace": workspace,
                    "software": software, "equipment_maintenance": maintenance,
                    "administration": admin, "marketing_cost": marketing,
                    "refund_amount": refunds, "interest": interest, "principal": principal,
                    "additional_capex": capex, "new_owner_cash": owner_cash, "loan_cash": loan_cash,
                })
                state["state_version"] += 1
                st.session_state.business_state = state
                st.success("Inputs saved. Existing ledger entries were not changed.")

elif page == "Operations & Inventory":
    st.subheader("Operations and inventory")
    previous_cash = latest["ending_cash"] if latest else float(state["funding"]["opening_cash"])
    previous_stock = latest["ending_stock_units"] if latest else int(inputs["opening_stock_units"])
    derived_capacity = math.floor(float(inputs["staff_hours"]) / float(inputs["hours_per_unit"]))
    st.write(f"**Derived capacity:** {derived_capacity} kits/month")
    st.write(f"**Available stock before production:** {previous_stock + int(inputs['restock_units'])} kits")
    st.write(f"**Requested demand:** {int(inputs['D0'])} kits")

    next_period = "2027-01" if not state["ledger"] else (
        pd.Period(state["ledger"][-1]["period"], freq="M") + 1
    ).strftime("%Y-%m")
    st.write(f"**Next simulation period:** {next_period}")

    if inputs.get("fixed_override_capacity") is not None:
        st.warning("Fixture-test override is active. Disable it before normal business simulation.")

    if st.button("Simulate next month", type="primary"):
        run_id = f"{TEAM_ID}-{next_period}-{uuid.uuid4().hex[:8]}"
        result = calculate_month(inputs, previous_cash, previous_stock, next_period, run_id)
        state["ledger"].append(result)
        state["last_result"] = result
        state["state_version"] += 1
        state["snapshot_id"] = f"{TEAM_ID}-{next_period}-{state['state_version']:03d}"
        state["base_period"] = next_period
        state["simulation_date"] = f"{next_period}-01"
        st.session_state.business_state = state
        st.success(f"Simulated {next_period}. Run ID: {run_id}")

    if latest:
        st.markdown("#### Latest production result")
        a, b, c, d = st.columns(4)
        a.metric("Attempted", latest["attempted"])
        b.metric("Failed", latest["failed"])
        c.metric("Sold", latest["sold"])
        d.metric("Ending stock", latest["ending_stock_units"])
        st.dataframe(pd.DataFrame([
            ["Requested demand", latest["requested"]],
            ["Production capacity", latest["capacity"]],
            ["Attempted builds", latest["attempted"]],
            ["Failed builds", latest["failed"]],
            ["Completed sales", latest["sold"]],
            ["Unserved demand", latest["unserved_demand"]],
            ["Build hours used", latest["build_hours"]],
        ], columns=["Metric", "Result"]), hide_index=True, use_container_width=True)
    st.caption("Production rule: capacity = floor(staff hours / hours per kit); attempted = minimum of demand, capacity, and available stock.")

elif page == "Finance":
    st.subheader("Finance")
    if not state["ledger"]:
        st.info("Run a simulated month to populate financial reports.")
    else:
        df = pd.DataFrame(state["ledger"])
        st.markdown("#### Income statement by period")
        st.dataframe(
            df[["period", "revenue", "refunds", "variable_expense", "fixed_expense",
                "marketing_expense", "operating_profit", "interest", "net_profit"]],
            hide_index=True, use_container_width=True,
        )
        st.markdown("#### Cash flow by period")
        st.dataframe(
            df[["period", "opening_cash", "revenue", "noncomponent_variable_expense",
                "fixed_expense", "marketing_expense", "restock_cash", "interest",
                "principal_paid", "capex_cash", "ending_cash"]],
            hide_index=True, use_container_width=True,
        )
        st.markdown("#### Financial trends")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df["period"], y=df["revenue"], name="Revenue", mode="lines+markers"))
        fig.add_trace(go.Scatter(x=df["period"], y=df["operating_profit"], name="Operating profit", mode="lines+markers"))
        fig.add_trace(go.Scatter(x=df["period"], y=df["ending_cash"], name="Closing cash", mode="lines+markers"))
        fig.update_layout(title="Revenue, profit, and cash", xaxis_title="Period", yaxis_title="USD")
        st.plotly_chart(fig, use_container_width=True)
        if float(df.iloc[-1]["ending_cash"]) < 1000:
            st.error("Cash is below the handbook's $1,000 warning threshold.")
        else:
            st.success("Latest closing cash is at or above $1,000.")
        st.caption("Profit and cash are different: component costs are expensed when consumed, while component cash outflow occurs when stock is purchased.")

elif page == "AP Calculus":
    st.subheader("AP Calculus business model")
    model = calculus_model(inputs)
    st.markdown("#### Foundation: demand and profit optimization")
    st.latex(r"q(p)=2D_0-\frac{D_0}{p_0}p")
    st.latex(r"P(p)=(p-v)q(p)-F")
    st.latex(r"P'(p)=2D_0+\frac{D_0}{p_0}v-2\frac{D_0}{p_0}p")
    st.write(
        f"Current model parameters: D₀={model['D0']:.2f}, p₀=${model['p0']:.2f}, "
        f"v=${model['v']:.2f} per attempted kit, F=${model['F']:.2f}, "
        f"capacity={model['capacity']} kits."
    )
    st.write("Price domain: 0 ≤ p ≤ 2p₀.")
    best = model["best"]
    st.metric("Best tested continuous constrained price", f"${best['Price']:,.2f}")
    st.write(
        f"At that candidate: demand ≈ {best['Demand estimate']:.2f} kits, "
        f"constrained sales ≈ {best['Constrained sales']:.2f}, "
        f"continuous profit ≈ ${best['Continuous profit']:,.2f}."
    )
    st.dataframe(model["candidates"].round(2), hide_index=True, use_container_width=True)

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=model["prices"], y=model["demand"], name="Demand estimate"))
    fig.add_trace(go.Scatter(x=model["prices"], y=model["sales"], name="Capacity-constrained sales"))
    fig.update_layout(title="Demand and capacity-constrained sales", xaxis_title="Price ($)", yaxis_title="Kits")
    st.plotly_chart(fig, use_container_width=True)

    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=model["prices"], y=model["profit"], name="Continuous profit"))
    fig2.update_layout(title="Continuous constrained profit", xaxis_title="Price ($)", yaxis_title="Profit ($)")
    st.plotly_chart(fig2, use_container_width=True)

    st.markdown("#### Applied: capacity boundary")
    if model["corner"] is not None and 0 <= model["corner"] <= 2 * model["p0"]:
        st.write(f"Capacity corner price: **${model['corner']:.2f}**.")
        st.write("Evaluate the endpoints, capacity corner, and feasible critical points.")
    else:
        st.write("No capacity corner falls inside the selected price domain.")

    st.markdown("#### Advanced: accumulated rates exercise")
    st.latex(r"r(t)=100+20t,\quad c(t)=60+5t,\quad 0\leq t\leq 10")
    st.latex(r"\int_0^{10}r(t)\,dt=2000")
    st.latex(r"\int_0^{10}c(t)\,dt=850")
    st.success("Accumulated net change = $1,150 for the handbook's separate 10-day rate fixture.")
    st.warning(
        "The continuous model is not the monthly transaction ledger. Real simulated kit sales are whole units. "
        "This page is an instructional model, not an automatic price-change tool."
    )

elif page == "Ledger & Save/Load":
    st.subheader("Ledger and snapshot management")
    st.markdown("#### Current ledger")
    if state["ledger"]:
        ledger_df = pd.DataFrame(state["ledger"])
        st.dataframe(ledger_df, use_container_width=True, hide_index=True)
        csv_data = ledger_df.to_csv(index=False).encode("utf-8")
        st.download_button("Download ledger CSV", csv_data, "team-rob-ledger.csv", "text/csv")
    else:
        st.info("The ledger is empty. No monthly transactions have been recorded.")

    snapshot_json = json.dumps(state, indent=2)
    st.download_button(
        "Download current snapshot JSON",
        snapshot_json,
        "team-rob-snapshot.json",
        "application/json",
        type="primary",
    )

    uploaded = st.file_uploader("Load a TEAM-ROB JSON snapshot", type=["json"])
    if uploaded is not None:
        try:
            imported = json.load(uploaded)
            errors = validate_snapshot(imported)
            if errors:
                for error in errors:
                    st.error(error)
            else:
                if st.button("Confirm snapshot import"):
                    st.session_state.business_state = imported
                    st.success("Snapshot imported. Verify the version and ledger before continuing.")
                    st.rerun()
        except json.JSONDecodeError:
            st.error("The uploaded file is not valid JSON.")

    st.markdown("#### Current snapshot metadata")
    st.json({
        "team_id": state["team_id"],
        "pathway_id": state["pathway_id"],
        "snapshot_id": state["snapshot_id"],
        "state_version": state["state_version"],
        "base_period": state["base_period"],
        "approval_status": state["approval_status"],
    })

st.divider()
st.caption(
    "TEAM-ROB Stage 1 prototype · Manual AI handoff · No AI API calls, real payments, "
    "real customers, or automatic external actions. Save JSON regularly."
)
