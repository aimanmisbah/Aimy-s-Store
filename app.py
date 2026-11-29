
import streamlit as st
import datetime

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Aimy's Store",
    page_icon="🛒",
    layout="centered"
)

# ==========================================
# SESSION STATE
# ==========================================

if "cart_items" not in st.session_state:
    st.session_state["cart_items"] = []

if "receipt_generated" not in st.session_state:
    st.session_state["receipt_generated"] = False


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

        if item_name.strip() == "":
            st.error("Please enter an item name.")

        elif price <= 0:
            st.error("Please enter a valid price.")

        else:

            total_price = quantity * price

            st.session_state["cart_items"].append({
                "name": item_name.strip(),
                "quantity": int(quantity),
                "price": float(price),
                "total_price": float(total_price)
            })

            st.session_state["receipt_generated"] = False

            st.success(f"{item_name} added successfully!")


# ==========================================
# DISPLAY SHOPPING ITEMS
# ==========================================

st.divider()

st.header("Shopping Cart")

cart = st.session_state["cart_items"]

if len(cart) > 0:

    total_quantity = sum(
        item["quantity"] for item in cart
    )

    total_amount = sum(
        item["total_price"] for item in cart
    )

    for index, item in enumerate(cart):

        st.markdown(f"**Item {index + 1}: {item['name']}**")

        st.write(
            f"Quantity: {item['quantity']} units"
        )

        st.write(
            f"Price per item: PKR {item['price']:,.2f}"
        )

        st.write(
            f"Total Price: PKR {item['total_price']:,.2f}"
        )

        st.divider()

    st.metric("Total Quantity", total_quantity)

    st.metric(
        "Net Amount",
        f"PKR {total_amount:,.2f}"
    )

    # Remove individual item
    remove_number = st.selectbox(
        "Select item to remove",
        options=list(range(len(cart))),
        format_func=lambda x: cart[x]["name"],
        key="remove_item_select"
    )

    if st.button("Remove Selected Item"):
        cart.pop(remove_number)
        st.session_state["receipt_generated"] = False
        st.rerun()

    if st.button("Clear All Items"):
        st.session_state["cart_items"] = []
        st.session_state["receipt_generated"] = False
        st.rerun()


    # ======================================
    # PAYMENT SECTION
    # ======================================

    st.divider()

    st.header("Payment Details")

    payment_method = st.radio(
        "Select Payment Method",
        ["Cash", "Card"],
        horizontal=True
    )

    received_amount = 0.0
    change = 0.0
    bank_account = ""

    if payment_method == "Cash":

        received_amount = st.number_input(
            "Enter Received Amount (PKR)",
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
                f"Remaining Amount: PKR "
                f"{total_amount - received_amount:,.2f}"
            )

    else:

        bank_account = st.text_input(
            "Enter 13-digit Bank Account Number",
            max_chars=13,
            type="password",
            key="bank_account"
        )

        st.info(
            "This is a demonstration billing system. "
            "Real card payments require a secure bank or "
            "payment gateway integration. Never enter a real "
            "bank PIN into this demo."
        )


    # ======================================
    # GENERATE RECEIPT
    # ======================================

    if st.button(
        "Generate Receipt",
        use_container_width=True
    ):

        if payment_method == "Cash":

            if received_amount < total_amount:
                st.error("Insufficient payment.")

            else:
                st.session_state["receipt_generated"] = True

        elif payment_method == "Card":

            if not bank_account.isdigit() or len(bank_account) != 13:
                st.error(
                    "Bank account number must contain exactly 13 digits."
                )

            else:
                st.error(
                    "Card payment has not been processed. "
                    "Connect a secure payment gateway before accepting "
                    "real card payments."
                )


    # ======================================
    # PRINT RECEIPT
    # ======================================

    if st.session_state["receipt_generated"]:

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

        now = datetime.datetime.now()

        date_text = now.strftime("%d-%m-%Y")
        time_text = now.strftime("%I:%M:%S %p")

        left, right = st.columns(2)

        with left:
            st.write(f"**Date:** {date_text}")

        with right:
            st.markdown(
                f"<div style='text-align:right;'>"
                f"**Time:** {time_text}</div>",
                unsafe_allow_html=True
            )

        st.divider()

        # Item details

        for index, item in enumerate(cart):

            st.markdown(f"**{index + 1}. {item['name']}**")

            st.write(
                f"Quantity: {item['quantity']}"
            )

            st.write(
                f"Price: PKR {item['price']:,.2f}"
            )

            st.write(
                f"Amount: PKR {item['total_price']:,.2f}"
            )

            st.divider()

        # Amount summary

        st.write(f"**Total Quantity:** {total_quantity}")

        st.write("")

        st.write(
            f"**Net Amount:** PKR {total_amount:,.2f}"
        )

        st.write(
            f"**Received Amount:** PKR {received_amount:,.2f}"
        )

        st.write(
            f"**Change:** PKR {change:,.2f}"
        )

        st.divider()

        # Payment information

        st.write(f"**Payment Method:** {payment_method}")

        st.divider()

        # Thank you message

        st.markdown(
            """
            <div style="text-align:center;">
                <h4>Thank You for Shopping!</h4>
                <p>Hoping to see you again soon!</p>
                <p><b>Aimy's Store</b></p>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.divider()

        st.success("Receipt generated successfully!")

        st.button(
            "🖨️ Print Receipt",
            on_click=None,
            help="Use your browser's Ctrl + P option to print the receipt."
        )

else:

    st.info("Your shopping cart is empty. Add your first item above.")
