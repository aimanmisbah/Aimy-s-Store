
import streamlit as st
from supabase import create_client
from datetime import datetime
from zoneinfo import ZoneInfo
from decimal import Decimal, InvalidOperation
import secrets
import csv
import io
import json
import textwrap


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Aimy's Store",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded"
)

PKT = ZoneInfo("Asia/Karachi")
STORE_NAME = "Aimy's Store"
RECEIPT_WIDTH = 42


# ============================================================
# SESSION STATE
# ============================================================

if "cart_items" not in st.session_state:
    st.session_state["cart_items"] = []

if "current_receipt" not in st.session_state:
    st.session_state["current_receipt"] = None

if "sale_cycle" not in st.session_state:
    st.session_state["sale_cycle"] = 0


# ============================================================
# SUPABASE CONNECTION
# ============================================================

@st.cache_resource
def get_supabase_client(url, key):
    return create_client(url, key)


try:
    supabase_url = st.secrets["SUPABASE_URL"]
    supabase_key = st.secrets["SUPABASE_KEY"]

    supabase = get_supabase_client(supabase_url, supabase_key)

except Exception:
    st.error(
        "Supabase connection details are missing or incorrect. "
        "Please check SUPABASE_URL and SUPABASE_KEY in "
        "Streamlit Cloud → Manage app → Settings → Secrets."
    )
    st.stop()


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def money(value):
    """Convert a value into a safe Decimal amount."""
    try:
        return Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal("0.00")


def money_text(value):
    return f"Rs. {money(value):,.2f}"


def get_current_datetime():
    return datetime.now(PKT)


def fetch_products():
    response = (
        supabase.table("products")
        .select("*")
        .order("name")
        .execute()
    )
    return response.data or []


def fetch_sales(limit=500):
    response = (
        supabase.table("sales")
        .select("*")
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )
    return response.data or []


def calculate_cart_total():
    total = Decimal("0.00")
    quantity = 0

    for item in st.session_state["cart_items"]:
        total += money(item["price"]) * int(item["quantity"])
        quantity += int(item["quantity"])

    return total.quantize(Decimal("0.01")), quantity


def create_receipt_text(receipt):
    """Generate a neatly formatted text receipt."""

    width = RECEIPT_WIDTH

    def line():
        return "-" * width

    def center(text):
        return str(text).center(width)

    receipt_lines = []

    receipt_lines.append(center(STORE_NAME))
    receipt_lines.append(center("CASH RECEIPT"))
    receipt_lines.append(line())

    date_text = receipt["sale_date"]
    time_text = receipt["sale_time"]

    receipt_lines.append(
        f"Date: {date_text:<16} Time: {time_text}"
    )

    receipt_lines.append(
        f"Receipt No: {receipt['receipt_number']}"
    )

    receipt_lines.append(line())
    receipt_lines.append("ITEM DETAILS")
    receipt_lines.append(line())

    for item in receipt["items"]:
        name = str(item["name"])

        for wrapped_name in textwrap.wrap(name, width=width):
            receipt_lines.append(wrapped_name)

        quantity = int(item["quantity"])
        price = money(item["price"])
        total = money(item["total"])

        detail = (
            f"  {quantity} x {money_text(price)}"
        )

        amount = money_text(total)

        spaces = max(1, width - len(detail) - len(amount))

        receipt_lines.append(
            detail + (" " * spaces) + amount
        )

    receipt_lines.append(line())
    receipt_lines.append(
        f"Total Quantity: {receipt['total_quantity']}"
    )

    receipt_lines.append("")
    receipt_lines.append(
        f"Net Amount:       {money_text(receipt['net_amount'])}"
    )
    receipt_lines.append(
        f"Received Amount:  {money_text(receipt['received_amount'])}"
    )
    receipt_lines.append(
        f"Change:           {money_text(receipt['change_amount'])}"
    )

    receipt_lines.append(
        f"Payment: {receipt['payment_method']}"
    )

    receipt_lines.append(line())
    receipt_lines.append(center("Thank You for Shopping!"))
    receipt_lines.append(
        center("Hoping to see you again soon!")
    )
    receipt_lines.append(line())

    return "\n".join(receipt_lines)


def create_receipt_number(now):
    return (
        f"AS-{now.strftime('%Y%m%d-%H%M%S')}-"
        f"{secrets.token_hex(2).upper()}"
    )


def get_sale_items(sale):
    """Safely read items stored in the Supabase JSONB column."""
    items = sale.get("items", [])

    if isinstance(items, str):
        try:
            items = json.loads(items)
        except json.JSONDecodeError:
            return []

    return items if isinstance(items, list) else []


# ============================================================
# LOAD PRODUCTS
# ============================================================

try:
    products = fetch_products()

except Exception as error:
    st.error("Could not load products from Supabase.")
    st.caption(str(error))
    st.stop()


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.title("🛒 Aimy's Store")
    st.caption("Supermarket Billing System")

    st.divider()

    st.markdown("### Store Information")
    st.write("**Currency:** Pakistani Rupees (PKR)")
    st.write("**Timezone:** Pakistan Standard Time")

    st.divider()

    st.caption("Powered by Streamlit and Supabase")


# ============================================================
# MAIN HEADER
# ============================================================

st.title("🛒 Aimy's Store")
st.caption("Smart billing, product management and sales tracking.")

st.divider()


# ============================================================
# MAIN TABS
# ============================================================

billing_tab, products_tab, reports_tab = st.tabs(
    [
        "🧾 Billing",
        "📦 Product Management",
        "📊 Sales & Reports"
    ]
)


# ============================================================
# TAB 1: BILLING
# ============================================================

with billing_tab:

    # --------------------------------------------------------
    # SHOW COMPLETED RECEIPT
    # --------------------------------------------------------

    if st.session_state["current_receipt"] is not None:

        receipt = st.session_state["current_receipt"]

        st.success("Sale completed successfully!")

        st.subheader("Generated Receipt")

        receipt_text = create_receipt_text(receipt)

        st.code(receipt_text, language=None)

        st.download_button(
            label="⬇️ Download Receipt",
            data=receipt_text,
            file_name=f"{receipt['receipt_number']}.txt",
            mime="text/plain",
            use_container_width=True
        )

        if st.button(
            "➕ Start New Sale",
            use_container_width=True
        ):
            st.session_state["current_receipt"] = None
            st.session_state["cart_items"] = []
            st.rerun()

    else:

        # ----------------------------------------------------
        # PRODUCT SELECTION
        # ----------------------------------------------------

        st.subheader("Add Items")

        if not products:
            st.warning(
                "Your product catalogue is empty. "
                "Go to Product Management and add your products first."
            )

        else:

            product_names = [
                product["name"] for product in products
            ]

            with st.form("add_product_form"):

                selected_name = st.selectbox(
                    "Select Product",
                    options=product_names
                )

                selected_product = next(
                    product for product in products
                    if product["name"] == selected_name
                )

                st.info(
                    f"Product Price: {money_text(selected_product['price'])}"
                )

                quantity = st.number_input(
                    "Quantity",
                    min_value=1,
                    value=1,
                    step=1
                )

                add_item = st.form_submit_button(
                    "➕ Add to Cart",
                    use_container_width=True
                )

                if add_item:

                    existing_item = next(
                        (
                            item for item in st.session_state["cart_items"]
                            if item["product_id"] == selected_product["id"]
                        ),
                        None
                    )

                    if existing_item:
                        existing_item["quantity"] += int(quantity)

                    else:
                        st.session_state["cart_items"].append(
                            {
                                "product_id": selected_product["id"],
                                "name": selected_product["name"],
                                "price": float(money(selected_product["price"])),
                                "quantity": int(quantity)
                            }
                        )

                    st.rerun()

        st.divider()

        # ----------------------------------------------------
        # SHOPPING CART
        # ----------------------------------------------------

        st.subheader("Current Bill")

        cart = st.session_state["cart_items"]

        if not cart:

            st.info("No products added yet. Select products above.")

        else:

            for index, item in enumerate(cart):

                col1, col2, col3, col4 = st.columns(
                    [3, 1, 2, 1]
                )

                with col1:
                    st.write(f"**{item['name']}**")

                with col2:
                    st.write(f"Qty: {item['quantity']}")

                with col3:
                    item_total = (
                        money(item["price"]) *
                        int(item["quantity"])
                    )
                    st.write(money_text(item_total))

                with col4:
                    if st.button(
                        "🗑️",
                        key=f"remove_cart_{index}",
                        help="Remove this product"
                    ):
                        st.session_state["cart_items"].pop(index)
                        st.rerun()

            st.divider()

            net_amount, total_quantity = calculate_cart_total()

            col1, col2 = st.columns(2)

            with col1:
                st.metric(
                    "Total Quantity",
                    total_quantity
                )

            with col2:
                st.metric(
                    "Net Amount",
                    money_text(net_amount)
                )

            if st.button(
                "Clear Entire Cart",
                use_container_width=True
            ):
                st.session_state["cart_items"] = []
                st.rerun()

            st.divider()

            # ------------------------------------------------
            # PAYMENT SECTION
            # ------------------------------------------------

            st.subheader("Payment Details")

            payment_method = st.radio(
                "Select Payment Method",
                ["Cash", "Card"],
                horizontal=True,
                key=f"payment_method_{st.session_state['sale_cycle']}"
            )

            received_amount = net_amount
            change_amount = Decimal("0.00")
            card_confirmed = False

            if payment_method == "Cash":

                received_amount = st.number_input(
                    "Amount Received (Rs.)",
                    min_value=0.0,
                    value=float(net_amount),
                    step=100.0,
                    format="%.2f",
                    key=f"cash_received_{st.session_state['sale_cycle']}"
                )

                received_decimal = money(received_amount)

                change_amount = (
                    received_decimal - net_amount
                ).quantize(Decimal("0.01"))

                if received_decimal < net_amount:
                    st.error(
                        f"Insufficient amount. "
                        f"Remaining: {money_text(net_amount - received_decimal)}"
                    )
                else:
                    st.success(
                        f"Change to return: {money_text(change_amount)}"
                    )

            else:

                st.info(
                    "Complete the card payment using your external "
                    "card terminal or payment service."
                )

                card_confirmed = st.checkbox(
                    "I confirm that the card payment was successfully completed.",
                    key=f"card_confirm_{st.session_state['sale_cycle']}"
                )

                received_amount = float(net_amount)
                change_amount = Decimal("0.00")

            st.divider()

            # ------------------------------------------------
            # COMPLETE SALE
            # ------------------------------------------------

            can_complete_sale = (
                payment_method == "Cash"
                and money(received_amount) >= net_amount
            ) or (
                payment_method == "Card"
                and card_confirmed
            )

            if st.button(
                "✅ Complete Sale & Generate Receipt",
                type="primary",
                use_container_width=True,
                disabled=not can_complete_sale
            ):

                now = get_current_datetime()

                receipt_number = create_receipt_number(now)

                sale_items = []

                for item in st.session_state["cart_items"]:

                    price = money(item["price"])
                    qty = int(item["quantity"])
                    item_total = price * qty

                    sale_items.append(
                        {
                            "name": item["name"],
                            "price": float(price),
                            "quantity": qty,
                            "total": float(item_total)
                        }
                    )

                sale_data = {
                    "receipt_number": receipt_number,
                    "sale_date": now.date().isoformat(),
                    "sale_time": now.time().replace(
                        microsecond=0
                    ).isoformat(),
                    "items": sale_items,
                    "total_quantity": total_quantity,
                    "net_amount": float(net_amount),
                    "payment_method": payment_method,
                    "received_amount": float(money(received_amount)),
                    "change_amount": float(change_amount)
                }

                try:

                    supabase.table("sales").insert(
                        sale_data
                    ).execute()

                    st.session_state["current_receipt"] = sale_data
                    st.session_state["cart_items"] = []
                    st.session_state["sale_cycle"] += 1

                    st.rerun()

                except Exception as error:

                    st.error(
                        "The sale could not be saved. "
                        "Please check your internet connection and try again."
                    )

                    st.caption(str(error))


# ============================================================
# TAB 2: PRODUCT MANAGEMENT
# ============================================================

with products_tab:

    st.subheader("Product Catalogue")

    st.write(
        "Add products and prices here. "
        "Saved products will automatically appear in the Billing dropdown."
    )

    # --------------------------------------------------------
    # ADD NEW PRODUCT
    # --------------------------------------------------------

    st.markdown("### Add New Product")

    with st.form("add_new_product_form"):

        new_product_name = st.text_input(
            "Product Name",
            placeholder="e.g. Milk 1 Litre"
        )

        new_product_price = st.number_input(
            "Product Price (Rs.)",
            min_value=0.01,
            value=100.00,
            step=10.0,
            format="%.2f"
        )

        add_product_button = st.form_submit_button(
            "Save Product",
            use_container_width=True
        )

        if add_product_button:

            product_name = new_product_name.strip()

            if not product_name:
                st.error("Please enter a product name.")

            else:

                try:

                    supabase.table("products").insert(
                        {
                            "name": product_name,
                            "price": float(money(new_product_price))
                        }
                    ).execute()

                    st.success(
                        f"{product_name} added successfully!"
                    )

                    st.rerun()

                except Exception as error:

                    st.error(
                        "Could not add the product. "
                        "Check whether the product already exists."
                    )

                    st.caption(str(error))

    st.divider()

    # --------------------------------------------------------
    # EXISTING PRODUCTS
    # --------------------------------------------------------

    st.markdown("### Saved Products")

    try:
        products = fetch_products()

    except Exception as error:
        st.error("Could not retrieve the product catalogue.")
        st.caption(str(error))
        products = []

    if products:

        product_display = [
            {
                "Product": product["name"],
                "Price": money_text(product["price"])
            }
            for product in products
        ]

        st.dataframe(
            product_display,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # ----------------------------------------------------
        # EDIT PRODUCT
        # ----------------------------------------------------

        st.markdown("### Edit Product")

        product_names = [
            product["name"] for product in products
        ]

        edit_name = st.selectbox(
            "Choose Product to Edit",
            options=product_names,
            key="edit_product_selection"
        )

        selected_edit_product = next(
            product for product in products
            if product["name"] == edit_name
        )

        with st.form(
            f"edit_product_form_{selected_edit_product['id']}"
        ):

            edited_name = st.text_input(
                "Product Name",
                value=selected_edit_product["name"]
            )

            edited_price = st.number_input(
                "Product Price (Rs.)",
                min_value=0.01,
                value=float(selected_edit_product["price"]),
                step=10.0,
                format="%.2f"
            )

            update_button = st.form_submit_button(
                "Update Product",
                use_container_width=True
            )

            if update_button:

                updated_name = edited_name.strip()

                if not updated_name:
                    st.error("Product name cannot be empty.")

                else:

                    try:

                        supabase.table("products").update(
                            {
                                "name": updated_name,
                                "price": float(money(edited_price))
                            }
                        ).eq(
                            "id",
                            selected_edit_product["id"]
                        ).execute()

                        st.success("Product updated successfully!")
                        st.rerun()

                    except Exception as error:

                        st.error(
                            "Could not update the product. "
                            "The new name may already exist."
                        )

                        st.caption(str(error))

        st.divider()

        # ----------------------------------------------------
        # DELETE PRODUCT
        # ----------------------------------------------------

        st.markdown("### Delete Product")

        delete_name = st.selectbox(
            "Choose Product to Delete",
            options=product_names,
            key="delete_product_selection"
        )

        selected_delete_product = next(
            product for product in products
            if product["name"] == delete_name
        )

        confirm_delete = st.checkbox(
            f"I want to delete {delete_name}.",
            key=f"confirm_delete_{selected_delete_product['id']}"
        )

        if st.button(
            "🗑️ Delete Selected Product",
            disabled=not confirm_delete,
            use_container_width=True
        ):

            try:

                supabase.table("products").delete().eq(
                    "id",
                    selected_delete_product["id"]
                ).execute()

                st.success("Product deleted successfully!")
                st.rerun()

            except Exception as error:

                st.error("Could not delete the product.")
                st.caption(str(error))

        st.caption(
            "Deleting a product does not remove it from previously saved receipts."
        )

    else:

        st.info("No products have been added yet.")


# ============================================================
# TAB 3: SALES AND REPORTS
# ============================================================

with reports_tab:

    st.subheader("Sales Dashboard")

    today = get_current_datetime().date()

    try:

        all_sales = fetch_sales(limit=500)

        today_response = (
            supabase.table("sales")
            .select("*")
            .eq("sale_date", today.isoformat())
            .order("created_at", desc=True)
            .execute()
        )

        today_sales = today_response.data or []

    except Exception as error:

        st.error("Could not load sales records from Supabase.")
        st.caption(str(error))

        all_sales = []
        today_sales = []

    # --------------------------------------------------------
    # DAILY REPORT
    # --------------------------------------------------------

    st.markdown("### Today's Report")

    today_total = sum(
        (money(sale["net_amount"]) for sale in today_sales),
        Decimal("0.00")
    )

    cash_total = sum(
        (
            money(sale["net_amount"])
            for sale in today_sales
            if sale["payment_method"] == "Cash"
        ),
        Decimal("0.00")
    )

    card_total = sum(
        (
            money(sale["net_amount"])
            for sale in today_sales
            if sale["payment_method"] == "Card"
        ),
        Decimal("0.00")
    )

    today_quantity = sum(
        int(sale.get("total_quantity", 0))
        for sale in today_sales
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Total Sales",
            money_text(today_total)
        )

    with col2:
        st.metric(
            "Cash Sales",
            money_text(cash_total)
        )

    with col3:
        st.metric(
            "Card Sales",
            money_text(card_total)
        )

    with col4:
        st.metric(
            "Transactions",
            len(today_sales)
        )

    st.caption(
        f"Total items sold today: {today_quantity}"
    )

    st.divider()

    # --------------------------------------------------------
    # TODAY'S TRANSACTIONS
    # --------------------------------------------------------

    st.markdown("### Today's Transactions")

    if today_sales:

        for sale in today_sales:

            with st.expander(
                f"{sale['receipt_number']} | "
                f"{money_text(sale['net_amount'])} | "
                f"{sale['payment_method']}"
            ):

                st.write(
                    f"**Date:** {sale['sale_date']}"
                )

                st.write(
                    f"**Time:** {sale['sale_time']}"
                )

                st.write(
                    f"**Total Quantity:** {sale['total_quantity']}"
                )

                for item in get_sale_items(sale):

                    st.write(
                        f"- {item['name']} | "
                        f"Qty: {item['quantity']} | "
                        f"{money_text(item['total'])}"
                    )

                st.write(
                    f"**Net Amount:** {money_text(sale['net_amount'])}"
                )

                st.write(
                    f"**Received:** {money_text(sale['received_amount'])}"
                )

                st.write(
                    f"**Change:** {money_text(sale['change_amount'])}"
                )

    else:

        st.info("No sales recorded today.")

    st.divider()

    # --------------------------------------------------------
    # COMPLETE SALES HISTORY
    # --------------------------------------------------------

    st.markdown("### Sales History")

    if all_sales:

        history_rows = []

        for sale in all_sales:

            history_rows.append(
                {
                    "Receipt Number": sale["receipt_number"],
                    "Date": sale["sale_date"],
                    "Time": sale["sale_time"],
                    "Quantity": sale["total_quantity"],
                    "Net Amount (Rs.)": float(
                        money(sale["net_amount"])
                    ),
                    "Payment Method": sale["payment_method"],
                    "Received (Rs.)": float(
                        money(sale["received_amount"])
                    ),
                    "Change (Rs.)": float(
                        money(sale["change_amount"])
                    )
                }
            )

        st.dataframe(
            history_rows,
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "The history display shows the latest 500 transactions."
        )

        # ----------------------------------------------------
        # CSV BACKUP
        # ----------------------------------------------------

        csv_buffer = io.StringIO()

        csv_columns = [
            "Receipt Number",
            "Date",
            "Time",
            "Items",
            "Quantity",
            "Net Amount",
            "Payment Method",
            "Received Amount",
            "Change"
        ]

        writer = csv.DictWriter(
            csv_buffer,
            fieldnames=csv_columns
        )

        writer.writeheader()

        for sale in all_sales:

            writer.writerow(
                {
                    "Receipt Number": sale["receipt_number"],
                    "Date": sale["sale_date"],
                    "Time": sale["sale_time"],
                    "Items": json.dumps(
                        get_sale_items(sale),
                        ensure_ascii=False
                    ),
                    "Quantity": sale["total_quantity"],
                    "Net Amount": sale["net_amount"],
                    "Payment Method": sale["payment_method"],
                    "Received Amount": sale["received_amount"],
                    "Change": sale["change_amount"]
                }
            )

        st.download_button(
            "⬇️ Download Sales History (CSV)",
            data=csv_buffer.getvalue().encode("utf-8-sig"),
            file_name=f"aimys_store_sales_{today.isoformat()}.csv",
            mime="text/csv",
            use_container_width=True
        )

    else:

        st.info("No sales history is available yet.")


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "© Aimy's Store | Billing and Sales Management System"
)
