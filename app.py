
import streamlit as st
import csv
import os
import json
import uuid
import datetime
from zoneinfo import ZoneInfo

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Aimy's Store",
    page_icon="🛒",
    layout="centered"
)

CSV_FILE = "sales_history.csv"

# ==========================================
# SESSION STATE
# ==========================================

if "cart_items" not in st.session_state:
    st.session_state["cart_items"] = []

if "current_receipt" not in st.session_state:
    st.session_state["current_receipt"] = None


# ==========================================
# CSV STORAGE FUNCTIONS
# ==========================================

def read_sales():

    if not os.path.exists(CSV_FILE):
        return []

    try:
        with open(CSV_FILE, "r", newline="", encoding="utf-8") as file:
            return list(csv.DictReader(file))

    except (OSError, csv.Error):
        return []


def save_sale(sale):

    file_exists = os.path.exists(CSV_FILE)

    fields = [
        "receipt_number",
        "date",
        "time",
        "items",
        "total_quantity",
        "net_amount",
        "payment_method",
        "received_amount",
        "change"
    ]

    with open(CSV_FILE, "a", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(file, fieldnames=fields)

        if not file_exists or os.path.getsize(CSV_FILE) == 0:
            writer.writeheader()

        writer.writerow(sale)


# ==========================================
# STORE HEADING
# ==========================================

st.title("🛒 Aimy's Store")
st.subheader("Supermarket Billing System")

st.divider()


# ==========================================
# ADD ITEMS
# ==========================================

st.header("Add Items")

with st.form("product_form", clear_on_submit=True):

    item_name = st.text_input("Item Name")

    col1, col2 = st.columns(2)

    with col1:
        quantity = st.number_input(
            "Quantity",
            min_value=1,
            value=1,
            step=1
        )

    with col2:
        price = st.number_input(
            "Price per Item (PKR)",
            min_value=0.0,
            value=0.0,
            step=10.0
        )

    add_item = st.form_submit_button(
        "➕ Add Item",
        use_container_width=True
    )

    if add_item:

        if not item_name.strip():
            st.error("Please enter an item name.")

        elif price <= 0:
            st.error("Please enter a valid price.")

        elif st.session_state["current_receipt"] is not None:
            st.error("Please start a new sale first.")

        else:

            total_price = quantity * price

            st.session_state["cart_items"].append({
                "name": item_name.strip(),
                "quantity": int(quantity),
                "price": float(price),
                "total_price": float(total_price)
            })

            st.success(f"{item_name} added successfully!")


# ==========================================
# SHOPPING CART
# ==========================================

st.divider()
st.header("Shopping Cart")

cart = st.session_state["cart_items"]

if cart:

    total_quantity = sum(
        item["quantity"] for item in cart
    )

    total_amount = sum(
        item["total_price"] for item in cart
    )

    for index, item in enumerate(cart):

        st.markdown(f"**{index + 1}. {item['name']}**")
        st.write(f"Quantity: {item['quantity']}")
        st.write(f"Price per item: PKR {item['price']:,.2f}")
        st.write(f"Total price: PKR {item['total_price']:,.2f}")

        st.divider()

    st.metric("Total Quantity", total_quantity)

    st.metric(
        "Net Amount",
        f"PKR {total_amount:,.2f}"
    )

    # ======================================
    # REMOVE ITEMS
    # ======================================

    if st.session_state["current_receipt"] is None:

        remove_number = st.selectbox(
            "Select item to remove",
            options=list(range(len(cart))),
            format_func=lambda x: cart[x]["name"],
            key="remove_item_select"
        )

        if st.button("Remove Selected Item"):
            cart.pop(remove_number)
            st.rerun()

        if st.button("Clear All Items"):
            st.session_state["cart_items"] = []
            st.rerun()

    # ======================================
    # PAYMENT DETAILS
    # ======================================

    if st.session_state["current_receipt"] is None:

        st.divider()
        st.header("Payment Details")

        payment_method = st.radio(
            "Select Payment Method",
            ["Cash", "Card"],
            horizontal=True
        )

        received_amount = 0.0
        change = 0.0

        if payment_method == "Cash":

            received_amount = st.number_input(
                "Amount Received (PKR)",
                min_value=0.0,
                value=0.0,
                step=100.0,
                key="cash_received"
            )

            change = received_amount - total_amount

            if received_amount >= total_amount:
                st.success(
                    f"Change: PKR {change:,.2f}"
                )

            else:
                st.warning(
                    f"Remaining: PKR "
                    f"{total_amount - received_amount:,.2f}"
                )

        else:

            st.info(
                "Card transactions must be completed using "
                "an actual bank terminal or payment gateway."
            )

            card_confirmed = st.checkbox(
                "I confirm that the card payment has been "
                "successfully completed."
            )

            received_amount = total_amount
            change = 0.0

        # ==================================
        # GENERATE RECEIPT AND SAVE SALE
        # ==================================

        if st.button(
            "Generate Receipt",
            use_container_width=True
        ):

            if payment_method == "Cash":

                if received_amount < total_amount:
                    st.error("Insufficient cash received.")

                else:
                    payment_valid = True

            else:
                payment_valid = card_confirmed

                if not payment_valid:
                    st.error("Please confirm completed card payment.")

            if payment_method == "Cash":
                payment_valid = received_amount >= total_amount

            if payment_valid:

                now = datetime.datetime.now(
                    ZoneInfo("Asia/Karachi")
                )

                receipt_number = (
                    "AIMY-" +
                    now.strftime("%Y%m%d") +
                    "-" +
                    uuid.uuid4().hex[:6].upper()
                )

                sale = {
                    "receipt_number": receipt_number,
                    "date": now.strftime("%d-%m-%Y"),
                    "time": now.strftime("%I:%M:%S %p"),
                    "items": json.dumps(cart),
                    "total_quantity": total_quantity,
                    "net_amount": f"{total_amount:.2f}",
                    "payment_method": payment_method,
                    "received_amount": f"{received_amount:.2f}",
                    "change": f"{change:.2f}"
                }

                try:
                    save_sale(sale)

                    st.session_state["current_receipt"] = sale

                    st.rerun()

                except OSError:
                    st.error("Unable to save the sale. Please try again.")


# ==========================================
# PRINT RECEIPT
# ==========================================

receipt = st.session_state["current_receipt"]

if receipt:

    st.divider()

    st.markdown(
        """
        <div style="text-align:center;">
            <h2>Aimy's Store</h2>
            <h3>Cash Receipt</h3>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.write(f"**Receipt Number:** {receipt['receipt_number']}")

    left, right = st.columns(2)

    with left:
        st.write(f"**Date:** {receipt['date']}")

    with right:
        st.markdown(
            f"<div style='text-align:right'>"
            f"**Time:** {receipt['time']}</div>",
            unsafe_allow_html=True
        )

    st.divider()

    receipt_items = json.loads(receipt["items"])

    for index, item in enumerate(receipt_items):

        st.markdown(f"**{index + 1}. {item['name']}**")

        st.write(f"Quantity: {item['quantity']}")
        st.write(f"Price: PKR {item['price']:,.2f}")
        st.write(f"Amount: PKR {item['total_price']:,.2f}")

        st.divider()

    st.write(
        f"**Total Quantity:** {receipt['total_quantity']}"
    )

    st.write("")

    st.write(
        f"**Net Amount:** PKR {float(receipt['net_amount']):,.2f}"
    )

    st.write(
        f"**Received Amount:** PKR "
        f"{float(receipt['received_amount']):,.2f}"
    )

    st.write(
        f"**Change:** PKR {float(receipt['change']):,.2f}"
    )

    st.divider()

    st.write(f"**Payment Method:** {receipt['payment_method']}")

    st.divider()

    st.markdown(
        """
        <div style="text-align:center;">
            <h4>Thank You for Shopping!</h4>
            <p>Hoping to see you again soon!</p>
            <b>Aimy's Store</b>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    st.success("Sale recorded successfully!")

    st.caption(
        "To print: use Ctrl + P in your browser."
    )

    if st.button("🆕 Start New Sale", use_container_width=True):

        st.session_state["cart_items"] = []
        st.session_state["current_receipt"] = None

        st.rerun()


# ==========================================
# SALES HISTORY
# ==========================================

st.divider()

st.header("📊 Sales History")

sales = read_sales()

if sales:

    total_sales = len(sales)

    lifetime_revenue = sum(
        float(sale["net_amount"]) for sale in sales
    )

    st.metric("Total Transactions", total_sales)

    st.metric(
        "Total Recorded Sales",
        f"PKR {lifetime_revenue:,.2f}"
    )

    # Daily report

    today = datetime.datetime.now(
        ZoneInfo("Asia/Karachi")
    ).strftime("%d-%m-%Y")

    today_sales = [
        sale for sale in sales
        if sale["date"] == today
    ]

    daily_revenue = sum(
        float(sale["net_amount"])
        for sale in today_sales
    )

    cash_sales = sum(
        float(sale["net_amount"])
        for sale in today_sales
        if sale["payment_method"] == "Cash"
    )

    card_sales = sum(
        float(sale["net_amount"])
        for sale in today_sales
        if sale["payment_method"] == "Card"
    )

    st.subheader("Today's Report")

    st.metric("Today's Transactions", len(today_sales))

    st.metric(
        "Today's Total Sales",
        f"PKR {daily_revenue:,.2f}"
    )

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Cash Sales",
            f"PKR {cash_sales:,.2f}"
        )

    with col2:
        st.metric(
            "Card Sales",
            f"PKR {card_sales:,.2f}"
        )

    # Previous transaction records

    st.subheader("Previous Transactions")

    for sale in reversed(sales):

        with st.expander(
            f"{sale['receipt_number']} | "
            f"{sale['date']} | "
            f"PKR {float(sale['net_amount']):,.2f}"
        ):

            st.write(f"Date: {sale['date']}")
            st.write(f"Time: {sale['time']}")

            st.write("Purchased Items:")

            for item in json.loads(sale["items"]):

                st.write(
                    f"{item['name']} | "
                    f"Quantity: {item['quantity']} | "
                    f"PKR {item['total_price']:,.2f}"
                )

            st.write(
                f"Total Quantity: {sale['total_quantity']}"
            )

            st.write(
                f"Net Amount: PKR {float(sale['net_amount']):,.2f}"
            )

            st.write(
                f"Payment: {sale['payment_method']}"
            )

            st.write(
                f"Received: PKR {float(sale['received_amount']):,.2f}"
            )

            st.write(
                f"Change: PKR {float(sale['change']):,.2f}"
            )

    # ======================================
    # DOWNLOAD SALES RECORDS
    # ======================================

    st.divider()

    csv_data = CSV_FILE

    with open(CSV_FILE, "rb") as file:
        csv_data = file.read()

    st.download_button(
        label="⬇️ Download Complete Sales History",
        data=csv_data,
        file_name="Aimys_Store_Sales_History.csv",
        mime="text/csv",
        use_container_width=True
    )

else:

    st.info("No previous sales have been recorded yet.")

st.divider()

st.caption("Aimy's Store | Supermarket Billing System")
