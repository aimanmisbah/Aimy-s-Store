
import streamlit as st
from supabase import create_client
from datetime import datetime
from zoneinfo import ZoneInfo
import uuid
import csv
import io

# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Al Rehman Traders",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded"
)

TIMEZONE = ZoneInfo("Asia/Karachi")


# =========================================================
# CUSTOM DESIGN
# =========================================================

st.markdown("""
<style>
    .main {
        background-color: #f7f8fa;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    .main-title {
        font-size: 34px;
        font-weight: 800;
        color: #173b35;
        margin-bottom: 0;
    }

    .subtitle {
        color: #64748b;
        font-size: 15px;
        margin-top: 4px;
        margin-bottom: 25px;
    }

    div[data-testid="stMetric"] {
        background: white;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #e5e7eb;
    }

    div.stButton > button {
        border-radius: 8px;
        font-weight: 600;
        min-height: 42px;
    }

    div[data-testid="stForm"] {
        background: white;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #e5e7eb;
    }
</style>
""", unsafe_allow_html=True)


# =========================================================
# SUPABASE CONNECTION
# =========================================================

@st.cache_resource
def connect_supabase():
    supabase_url = st.secrets["SUPABASE_URL"].strip().rstrip("/")

    supabase_key = st.secrets["SUPABASE_KEY"].strip()

    return create_client(
        supabase_url,
        supabase_key
    )


try:
    supabase = connect_supabase()

except Exception as error:
    st.error("Unable to connect to Supabase.")
    st.caption(str(error))
    st.stop()


# =========================================================
# SESSION STATE
# =========================================================

if "cart_items" not in st.session_state:
    st.session_state["cart_items"] = []

if "current_receipt" not in st.session_state:
    st.session_state["current_receipt"] = None

if "billing_type" not in st.session_state:
    st.session_state["billing_type"] = "Retail"


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def money(amount):
    return f"Rs. {float(amount):,.2f}"


def get_products():
    result = (
        supabase.table("products")
        .select("*")
        .order("name")
        .execute()
    )
    return result.data or []


def get_sales():
    result = (
        supabase.table("sales")
        .select("*")
        .order("created_at", desc=True)
        .limit(1000)
        .execute()
    )
    return result.data or []


def get_product_price(product, price_type):

    if price_type == "Retail":
        value = product.get("retail_price")

        # Use old price as a fallback for existing products
        if value is None:
            value = product.get("price")

    else:
        value = product.get("wholesale_price")

    if value is None:
        return None

    return float(value)


def build_receipt(sale):

    lines = []

    lines.append("          AL REHMAN TRADERS")
    lines.append("               CASH RECEIPT")
    lines.append("=" * 38)

    lines.append(f"Date: {sale['sale_date']}")
    lines.append(f"Time: {sale['sale_time']}")
    lines.append(f"Receipt No: {sale['receipt_number']}")
    lines.append(f"Billing Type: {sale['price_type']}")

    lines.append("-" * 38)

    for item in sale["items"]:

        lines.append(item["name"])

        lines.append(
            f"{item['quantity']} x "
            f"{money(item['unit_price'])} = "
            f"{money(item['line_total'])}"
        )

    lines.append("-" * 38)

    lines.append(
        f"Total Quantity: {sale['total_quantity']}"
    )

    lines.append("")

    lines.append(
        f"Net Amount: {money(sale['net_amount'])}"
    )

    lines.append(
        f"Received: {money(sale['received_amount'])}"
    )

    lines.append(
        f"Change: {money(sale['change_amount'])}"
    )

    lines.append("")

    lines.append(
        f"Payment Method: {sale['payment_method']}"
    )

    lines.append("=" * 38)
    lines.append("")
    lines.append("       Thank You for Shopping!")
    lines.append("   Hoping to see you again soon!")

    return "\n".join(lines)


# =========================================================
# HEADER
# =========================================================

st.markdown(
    '<div class="main-title">🛒 AL REHMAN TRADERS</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Supermarket Billing and Management System'
    '</div>',
    unsafe_allow_html=True
)


# =========================================================
# MAIN TABS
# =========================================================

billing_tab, product_tab, reports_tab = st.tabs([
    "🧾 Billing",
    "📦 Product Management",
    "📊 Sales & Reports"
])


# =========================================================
# BILLING SECTION
# =========================================================

with billing_tab:

    st.subheader("New Customer Bill")

    try:
        products = get_products()

    except Exception as error:
        st.error("Could not load products from Supabase.")
        st.caption(str(error))
        products = []

    # -----------------------------------------------------
    # RETAIL / WHOLESALE SELECTION
    # -----------------------------------------------------

    st.markdown("### Select Billing Type")

    price_type = st.selectbox(
        "Choose price category",
        ["Retail", "Wholesale"],
        key="billing_type"
    )

    st.info(
        f"Current billing mode: {price_type}. "
        "The selected price category will apply to new items."
    )

    st.divider()

    # -----------------------------------------------------
    # ADD PRODUCTS
    # -----------------------------------------------------

    st.markdown("### Add Products")

    if products:

        product_names = [
            product["name"] for product in products
        ]

        selected_name = st.selectbox(
            "Select Product",
            product_names,
            key="billing_product"
        )

        selected_product = next(
            product for product in products
            if product["name"] == selected_name
        )

        selected_price = get_product_price(
            selected_product,
            price_type
        )

        if selected_price is None:

            st.error(
                f"The {price_type} price for {selected_name} "
                "has not been entered. Please update it "
                "in Product Management."
            )

        else:

            col1, col2 = st.columns(2)

            with col1:
                st.metric(
                    "Selected Product",
                    selected_name
                )

            with col2:
                st.metric(
                    f"{price_type} Price",
                    money(selected_price)
                )

            quantity = st.number_input(
                "Enter Quantity",
                min_value=1,
                value=1,
                step=1,
                key="billing_quantity"
            )

            if st.button(
                "➕ Add Item to Bill",
                use_container_width=True
            ):

                st.session_state["cart_items"].append({
                    "name": selected_name,
                    "quantity": int(quantity),
                    "unit_price": selected_price,
                    "line_total": selected_price * int(quantity),
                    "price_type": price_type
                })

                st.session_state["current_receipt"] = None

                st.success("Product added to bill.")
                st.rerun()

    else:

        st.warning(
            "No products found. Add products in Product Management."
        )

    st.divider()

    # -----------------------------------------------------
    # CURRENT BILL
    # -----------------------------------------------------

    st.markdown("### Current Bill")

    cart = st.session_state["cart_items"]

    if cart:

        total_quantity = sum(
            item["quantity"] for item in cart
        )

        net_amount = sum(
            item["line_total"] for item in cart
        )

        for index, item in enumerate(cart):

            col1, col2, col3, col4 = st.columns([3, 1, 2, 1])

            with col1:
                st.write(f"**{item['name']}**")

            with col2:
                st.write(f"Qty: {item['quantity']}")

            with col3:
                st.write(money(item["line_total"]))

            with col4:

                if st.button(
                    "🗑️",
                    key=f"remove_item_{index}"
                ):

                    st.session_state["cart_items"].pop(index)
                    st.rerun()

        st.divider()

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Total Quantity",
                total_quantity
            )

        with col2:
            st.metric(
                "Net Amount",
                money(net_amount)
            )

        st.divider()

        # -------------------------------------------------
        # PAYMENT
        # -------------------------------------------------

        st.markdown("### Payment Details")

        payment_method = st.radio(
            "Select Payment Method",
            ["Cash", "Card"],
            horizontal=True,
            key="payment_method"
        )

        if payment_method == "Cash":

            received_amount = st.number_input(
                "Cash Received (Rs.)",
                min_value=0.0,
                value=float(net_amount),
                step=100.0,
                format="%.2f"
            )

            change_amount = received_amount - net_amount

            if received_amount < net_amount:

                st.warning(
                    "Received amount is less than the bill."
                )

                payment_confirmed = False

            else:

                st.metric(
                    "Change to Return",
                    money(change_amount)
                )

                payment_confirmed = True

        else:

            st.info(
                "Complete the card payment using your authorized "
                "payment terminal or payment gateway. "
                "Do not enter card numbers or PINs into this app."
            )

            payment_confirmed = st.checkbox(
                "I confirm that card payment was successfully completed."
            )

            received_amount = net_amount
            change_amount = 0.0

        # -------------------------------------------------
        # COMPLETE SALE
        # -------------------------------------------------

        if st.button(
            "✅ Complete Sale",
            use_container_width=True,
            disabled=not payment_confirmed
        ):

            now = datetime.now(TIMEZONE)

            receipt_number = (
                "ART-"
                + now.strftime("%Y%m%d")
                + "-"
                + uuid.uuid4().hex[:6].upper()
            )

            sale = {
                "receipt_number": receipt_number,
                "sale_date": now.strftime("%Y-%m-%d"),
                "sale_time": now.strftime("%H:%M:%S"),
                "price_type": price_type,
                "items": cart,
                "total_quantity": int(total_quantity),
                "net_amount": float(net_amount),
                "payment_method": payment_method,
                "received_amount": float(received_amount),
                "change_amount": float(change_amount)
            }

            try:

                supabase.table("sales").insert(sale).execute()

                st.session_state["current_receipt"] = sale
                st.session_state["cart_items"] = []

                st.success("Sale saved successfully!")
                st.rerun()

            except Exception as error:

                st.error("Could not save the sale.")
                st.caption(str(error))

    else:

        st.info("Your bill is currently empty.")

    # -----------------------------------------------------
    # COMPLETED RECEIPT
    # -----------------------------------------------------

    if st.session_state["current_receipt"]:

        st.divider()

        st.subheader("Completed Receipt")

        receipt_text = build_receipt(
            st.session_state["current_receipt"]
        )

        st.code(receipt_text, language=None)

        st.download_button(
            "⬇️ Download Receipt",
            data=receipt_text,
            file_name=(
                st.session_state["current_receipt"]["receipt_number"]
                + ".txt"
            ),
            mime="text/plain",
            use_container_width=True
        )

    if st.button("Clear Current Bill"):

        st.session_state["cart_items"] = []
        st.session_state["current_receipt"] = None

        st.rerun()


# =========================================================
# PRODUCT MANAGEMENT
# =========================================================

with product_tab:

    st.subheader("Product Management")

    st.write(
        "Add products and maintain separate retail "
        "and wholesale prices."
    )

    # -----------------------------------------------------
    # ADD PRODUCT
    # -----------------------------------------------------

    with st.form("add_product_form"):

        st.markdown("### Add New Product")

        new_name = st.text_input(
            "Product Name"
        )

        col1, col2 = st.columns(2)

        with col1:

            new_retail = st.number_input(
                "Retail Price (Rs.)",
                min_value=0.01,
                value=1.0,
                step=1.0
            )

        with col2:

            new_wholesale = st.number_input(
                "Wholesale Price (Rs.)",
                min_value=0.01,
                value=1.0,
                step=1.0
            )

        add_button = st.form_submit_button(
            "➕ Add Product",
            use_container_width=True
        )

        if add_button:

            if not new_name.strip():

                st.error("Please enter a product name.")

            elif new_retail <= 0 or new_wholesale <= 0:

                st.error("Both prices must be greater than zero.")

            else:

                try:

                    supabase.table("products").insert({
                        "name": new_name.strip(),
                        "price": new_retail,
                        "retail_price": new_retail,
                        "wholesale_price": new_wholesale
                    }).execute()

                    st.success("Product added successfully!")
                    st.rerun()

                except Exception as error:

                    st.error("Could not add product.")
                    st.caption(str(error))

    st.divider()

    # -----------------------------------------------------
    # EXISTING PRODUCTS
    # -----------------------------------------------------

    st.markdown("### Existing Products")

    try:

        products = get_products()

    except Exception as error:

        st.error("Could not load products.")
        st.caption(str(error))
        products = []

    if products:

        for product in products:

            retail_value = (
                product.get("retail_price")
                if product.get("retail_price") is not None
                else product.get("price")
            )

            wholesale_value = product.get("wholesale_price")

            with st.expander(product["name"]):

                st.write(
                    "Retail Price:",
                    money(retail_value or 0)
                )

                st.write(
                    "Wholesale Price:",
                    money(wholesale_value or 0)
                )

                with st.form(
                    f"edit_product_{product['id']}"
                ):

                    edit_retail = st.number_input(
                        "Update Retail Price",
                        min_value=0.01,
                        value=float(retail_value or 1),
                        step=1.0
                    )

                    edit_wholesale = st.number_input(
                        "Update Wholesale Price",
                        min_value=0.01,
                        value=float(wholesale_value or 1),
                        step=1.0
                    )

                    update_button = st.form_submit_button(
                        "Save Price Changes"
                    )

                    if update_button:

                        try:

                            supabase.table("products").update({
                                "price": edit_retail,
                                "retail_price": edit_retail,
                                "wholesale_price": edit_wholesale
                            }).eq(
                                "id", product["id"]
                            ).execute()

                            st.success("Product prices updated.")
                            st.rerun()

                        except Exception as error:

                            st.error("Could not update product.")
                            st.caption(str(error))

                if st.button(
                    "🗑️ Delete Product",
                    key=f"delete_product_{product['id']}"
                ):

                    try:

                        supabase.table("products").delete().eq(
                            "id", product["id"]
                        ).execute()

                        st.success("Product deleted.")
                        st.rerun()

                    except Exception as error:

                        st.error("Could not delete product.")
                        st.caption(str(error))

    else:

        st.info("No products available.")


# =========================================================
# SALES AND REPORTS
# =========================================================

with reports_tab:

    st.subheader("Sales History and Reports")

    try:

        sales = get_sales()

    except Exception as error:

        st.error("Could not load sales history.")
        st.caption(str(error))
        sales = []

    if sales:

        today = datetime.now(TIMEZONE).strftime("%Y-%m-%d")

        today_sales = [
            sale for sale in sales
            if sale["sale_date"] == today
        ]

        today_total = sum(
            float(sale["net_amount"])
            for sale in today_sales
        )

        cash_total = sum(
            float(sale["net_amount"])
            for sale in today_sales
            if sale["payment_method"] == "Cash"
        )

        card_total = sum(
            float(sale["net_amount"])
            for sale in today_sales
            if sale["payment_method"] == "Card"
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "Today's Sales",
                money(today_total)
            )

        with col2:
            st.metric(
                "Cash Sales",
                money(cash_total)
            )

        with col3:
            st.metric(
                "Card Sales",
                money(card_total)
            )

        st.write(
            f"Today's Transactions: **{len(today_sales)}**"
        )

        st.divider()

        st.markdown("### Sales History")

        for sale in sales:

            with st.expander(
                f"{sale['receipt_number']} | "
                f"{sale['sale_date']} | "
                f"{money(sale['net_amount'])}"
            ):

                st.write(
                    "Billing Type:",
                    sale.get("price_type", "Retail")
                )

                st.write(
                    "Payment Method:",
                    sale["payment_method"]
                )

                st.write(
                    "Total Quantity:",
                    sale["total_quantity"]
                )

                st.write(
                    "Received:",
                    money(sale["received_amount"])
                )

                st.write(
                    "Change:",
                    money(sale["change_amount"])
                )

                st.markdown("**Products purchased**")

                for item in sale["items"]:

                    st.write(
                        f"{item['name']} | "
                        f"Quantity: {item['quantity']} | "
                        f"Total: {money(item['line_total'])}"
                    )

        # -------------------------------------------------
        # DOWNLOAD SALES HISTORY
        # -------------------------------------------------

        csv_buffer = io.StringIO()

        writer = csv.writer(csv_buffer)

        writer.writerow([
            "Receipt Number",
            "Date",
            "Time",
            "Billing Type",
            "Payment Method",
            "Total Quantity",
            "Net Amount",
            "Received Amount",
            "Change Amount"
        ])

        for sale in sales:

            writer.writerow([
                sale["receipt_number"],
                sale["sale_date"],
                sale["sale_time"],
                sale.get("price_type", "Retail"),
                sale["payment_method"],
                sale["total_quantity"],
                sale["net_amount"],
                sale["received_amount"],
                sale["change_amount"]
            ])

        st.download_button(
            "⬇️ Download Sales History CSV",
            data=csv_buffer.getvalue(),
            file_name="al_rehman_traders_sales.csv",
            mime="text/csv",
            use_container_width=True
        )

    else:

        st.info("No sales have been recorded yet.")
