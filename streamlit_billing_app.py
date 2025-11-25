import streamlit as st
import json
import os
from datetime import datetime
from dataclasses import dataclass
from typing import List, Optional
import tempfile
import subprocess
import platform
import webbrowser

# Data models
@dataclass
class BillItem:
    name: str
    quantity: float
    rate: float
    
    @property
    def amount(self) -> float:
        return self.quantity * self.rate

@dataclass
class Bill:
    bill_number: int
    date: str
    customer_name: str
    customer_phone: str
    items: List[BillItem]
    payment_status: str = "pending"  # "pending", "partial", or "paid"
    payment_date: Optional[str] = None
    paid_amount: float = 0.0
    payment_history: List[dict] = None
    
    def __post_init__(self):
        if self.payment_history is None:
            self.payment_history = []
    
    @property
    def total(self) -> float:
        return sum(item.amount for item in self.items)
    
    def get_pending_amount(self) -> float:
        """Calculate remaining amount to be paid"""
        return max(0, self.total - self.paid_amount)

# Store configuration
STORE_CONFIG = {
    "name": "NARESH KUMAR GRAIN MERCHANT",
    "address": "Shankerpally,Gunj road ",
    "phone": "PHONE:9441178278"
}

class BillService:
    def __init__(self):
        self.bills_file = os.path.join(os.path.dirname(__file__), 'bills_data.json')
        self.counter_file = os.path.join(os.path.dirname(__file__), 'bill_counter.txt')
        self.bills_dir = os.path.join(os.path.dirname(__file__), 'bills')
        self._ensure_directories()
    
    def _ensure_directories(self):
        """Create necessary directories if they don't exist"""
        try:
            if not os.path.exists(self.bills_dir):
                os.makedirs(self.bills_dir)
        except Exception as e:
            st.error(f"Could not create bills directory: {e}")
    
    def get_next_bill_number(self) -> int:
        """Get the next bill number from file or start from 1"""
        try:
            with open(self.counter_file, 'r') as f:
                return int(f.read().strip()) + 1
        except (FileNotFoundError, ValueError):
            return 1
    
    def save_bill_number(self, bill_number: int):
        """Save current bill number to file"""
        try:
            with open(self.counter_file, 'w') as f:
                f.write(str(bill_number))
        except Exception as e:
            st.error(f"Could not save bill number: {e}")
    
    def save_bill_json(self, bill_data: dict) -> bool:
        """Save bill as individual JSON file"""
        try:
            filename = os.path.join(self.bills_dir, f"bill_{bill_data['bill_number']}.json")
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(bill_data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            st.error(f"Could not save bill: {e}")
            return False
    
    def create_bill(self, customer_name: str, customer_phone: str, items: List[BillItem]) -> Bill:
        """Create and save a new bill"""
        bill_number = self.get_next_bill_number()
        
        bill = Bill(
            bill_number=bill_number,
            date=datetime.now().isoformat(),
            customer_name=customer_name,
            customer_phone=customer_phone,
            items=items
        )
        
        # Prepare bill data for JSON storage
        bill_data = {
            'bill_number': bill.bill_number,
            'date': bill.date,
            'customer_name': bill.customer_name,
            'customer_phone': bill.customer_phone,
            'items': [{'name': item.name, 'quantity': item.quantity, 'rate': item.rate, 'amount': item.amount} for item in bill.items],
            'total': bill.total,
            'payment_status': bill.payment_status,
            'payment_date': bill.payment_date
        }
        
        # Save the bill
        if self.save_bill_json(bill_data):
            self.save_bill_number(bill_number)
            return bill
        return None
    
    def load_bills(self) -> List[Bill]:
        """Load all bills from the bills directory"""
        bills = []
        try:
            if os.path.exists(self.bills_dir):
                for filename in os.listdir(self.bills_dir):
                    if filename.startswith('bill_') and filename.endswith('.json'):
                        filepath = os.path.join(self.bills_dir, filename)
                        try:
                            with open(filepath, 'r', encoding='utf-8') as f:
                                bill_data = json.load(f)
                                items = [BillItem(name=item['name'], quantity=item['quantity'], rate=item['rate']) 
                                       for item in bill_data['items']]
                                bill = Bill(
                                    bill_number=bill_data['bill_number'],
                                    date=bill_data['date'],
                                    customer_name=bill_data.get('customer_name', ''),
                                    customer_phone=bill_data.get('customer_phone', ''),
                                    items=items,
                                    payment_status=bill_data.get('payment_status', 'pending'),
                                    payment_date=bill_data.get('payment_date', None),
                                    paid_amount=bill_data.get('paid_amount', 0.0),
                                    payment_history=bill_data.get('payment_history', [])
                                )
                                bills.append(bill)
                        except (json.JSONDecodeError, KeyError) as e:
                            st.warning(f"Error loading bill from {filename}: {e}")
        except Exception as e:
            st.error(f"Error loading bills: {e}")
        
        return sorted(bills, key=lambda x: x.bill_number, reverse=True)
    
    def generate_bill_text(self, bill: Bill) -> str:
        """Generate printable bill text"""
        bill_time = datetime.fromisoformat(bill.date) if isinstance(bill.date, str) else bill.date
        
        bill_text = f"""
        ESTIMATE/QUOTATION
        
        {STORE_CONFIG['name']}
        {STORE_CONFIG['address']}
        {STORE_CONFIG['phone']}
        
No. : {bill.bill_number}                    DATE : {bill_time.strftime('%d/%m/%y')}
{bill.customer_name.upper() or 'CUSTOMER'} 
Ph : {bill.customer_phone}
{"="*55}
SNo Item                    Qty   Rate   Amount
{"="*55}
"""
        
        for i, item in enumerate(bill.items, 1):
            qty_str = f"{item.quantity:,.3f}" if item.quantity % 1 else f"{item.quantity:,.0f}"
            bill_text += f"{i:<3} {item.name:<20} {qty_str:>6} {item.rate:>6.2f} {item.amount:>8.2f}\n"
        
        bill_text += f"""{"="*55}
                                        {bill.total:>8.2f}
{bill_time.strftime('%H:%M:%S')}                           {"="*8}


        THANK YOU VISIT AGAIN
"""
        return bill_text
    
    def print_to_external_printer(self, bill: Bill) -> bool:
        """Print bill to external printer"""
        try:
            bill_text = self.generate_bill_text(bill)
            
            # Create a temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as temp_file:
                temp_file.write(bill_text)
                temp_file_path = temp_file.name
            
            # Print based on operating system
            system = platform.system().lower()
            
            if system == "windows":
                # Windows - use notepad to print
                subprocess.run(['notepad', '/p', temp_file_path], check=True)
            elif system == "darwin":  # macOS
                # macOS - use lpr command
                subprocess.run(['lpr', temp_file_path], check=True)
            elif system == "linux":
                # Linux - use lpr command
                subprocess.run(['lpr', temp_file_path], check=True)
            else:
                # Fallback - open with default application
                webbrowser.open(temp_file_path)
            
            # Clean up temp file after a delay (Windows might need the file)
            # Note: In production, you might want to handle this cleanup better
            return True
            
        except Exception as e:
            st.error(f"Failed to print: {e}")
            return False
    
    def print_bill_browser(self, bill: Bill):
        """Generate printable HTML version for browser printing"""
        bill_text = self.generate_bill_text(bill)
        
        # Convert to HTML with proper formatting
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Bill #{bill.bill_number}</title>
            <style>
                body {{ 
                    font-family: 'Courier New', monospace; 
                    margin: 20px;
                    font-size: 12px;
                    line-height: 1.2;
                }}
                .bill-content {{ 
                    white-space: pre-wrap; 
                    max-width: 400px;
                    margin: 0 auto;
                }}
                @media print {{
                    body {{ margin: 0; }}
                    .bill-content {{ max-width: none; }}
                }}
            </style>
            <script>
                window.onload = function() {{
                    window.print();
                }}
            </script>
        </head>
        <body>
            <div class="bill-content">{bill_text}</div>
        </body>
        </html>
        """
        return html_content
    
    def mark_as_paid(self, bill_number: int) -> bool:
        """Mark a bill as paid"""
        try:
            filename = os.path.join(self.bills_dir, f"bill_{bill_number}.json")
            if os.path.exists(filename):
                with open(filename, 'r', encoding='utf-8') as f:
                    bill_data = json.load(f)
                
                bill_data['payment_status'] = 'paid'
                bill_data['payment_date'] = datetime.now().isoformat()
                
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(bill_data, f, indent=2, ensure_ascii=False)
                
                return True
            return False
        except Exception as e:
            st.error(f"Could not update payment status: {e}")
            return False
    
    def mark_as_pending(self, bill_number: int) -> bool:
        """Mark a bill as pending"""
        try:
            filename = os.path.join(self.bills_dir, f"bill_{bill_number}.json")
            if os.path.exists(filename):
                with open(filename, 'r', encoding='utf-8') as f:
                    bill_data = json.load(f)
                
                bill_data['payment_status'] = 'pending'
                bill_data['payment_date'] = None
                
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(bill_data, f, indent=2, ensure_ascii=False)
                
                return True
            return False
        except Exception as e:
            st.error(f"Could not update payment status: {e}")
            return False
    
    def get_bills_by_status(self, status: str) -> List[Bill]:
        """Get bills filtered by payment status"""
        all_bills = self.load_bills()
        if isinstance(status, list):
            return [bill for bill in all_bills if bill.payment_status in status]
        return [bill for bill in all_bills if bill.payment_status == status]
    
    def load_bill(self, bill_number: int) -> Optional[Bill]:
        """Load a specific bill by bill number"""
        try:
            filename = os.path.join(self.bills_dir, f"bill_{bill_number}.json")
            if os.path.exists(filename):
                with open(filename, 'r', encoding='utf-8') as f:
                    bill_data = json.load(f)
                    items = [BillItem(name=item['name'], quantity=item['quantity'], rate=item['rate']) 
                           for item in bill_data['items']]
                    bill = Bill(
                        bill_number=bill_data['bill_number'],
                        date=bill_data['date'],
                        customer_name=bill_data.get('customer_name', ''),
                        customer_phone=bill_data.get('customer_phone', ''),
                        items=items,
                        payment_status=bill_data.get('payment_status', 'pending'),
                        payment_date=bill_data.get('payment_date', None),
                        paid_amount=bill_data.get('paid_amount', 0.0),
                        payment_history=bill_data.get('payment_history', [])
                    )
                    return bill
            return None
        except Exception as e:
            st.error(f"Error loading bill {bill_number}: {e}")
            return None
    
    def save_bill(self, bill: Bill) -> bool:
        """Save a bill to file"""
        try:
            filename = os.path.join(self.bills_dir, f"bill_{bill.bill_number}.json")
            bill_data = {
                'bill_number': bill.bill_number,
                'date': bill.date,
                'customer_name': bill.customer_name,
                'customer_phone': bill.customer_phone,
                'items': [{'name': item.name, 'quantity': item.quantity, 'rate': item.rate} for item in bill.items],
                'payment_status': bill.payment_status,
                'payment_date': bill.payment_date,
                'paid_amount': bill.paid_amount,
                'payment_history': bill.payment_history
            }
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(bill_data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            st.error(f"Error saving bill: {e}")
            return False
    
    def delete_bill(self, bill_number: int) -> bool:
        """Delete a bill completely"""
        try:
            filename = os.path.join(self.bills_dir, f"bill_{bill_number}.json")
            if os.path.exists(filename):
                os.remove(filename)
                return True
            return False
        except Exception as e:
            st.error(f"Could not delete bill: {e}")
            return False
    
    def record_payment(self, bill_number: int, payment_amount: float) -> bool:
        """Record a payment for a bill"""
        try:
            bill = self.load_bill(bill_number)
            if not bill:
                return False
            
            total_amount = bill.total
            new_paid_amount = bill.paid_amount + payment_amount
            
            # Update payment history
            payment_record = {
                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "amount": payment_amount
            }
            bill.payment_history.append(payment_record)
            
            # Update paid amount
            bill.paid_amount = min(new_paid_amount, total_amount)  # Can't pay more than total
            
            # Update payment status
            if bill.paid_amount >= total_amount:
                bill.payment_status = "paid"
                if not bill.payment_date:
                    bill.payment_date = datetime.now().strftime("%Y-%m-%d")
            elif bill.paid_amount > 0:
                bill.payment_status = "partial"
            else:
                bill.payment_status = "pending"
            
            self.save_bill(bill)
            return True
        except Exception as e:
            st.error(f"Error recording payment: {e}")
            return False

# Initialize session state
if 'bill_service' not in st.session_state:
    st.session_state.bill_service = BillService()

if 'current_items' not in st.session_state:
    st.session_state.current_items = []

if 'customer_name' not in st.session_state:
    st.session_state.customer_name = ""

if 'customer_phone' not in st.session_state:
    st.session_state.customer_phone = ""

# Streamlit UI Configuration
st.set_page_config(
    page_title="NARESH KUMAR GRAIN MERCHANT - Billing Software",
    page_icon="🧾",
    layout="wide"
)

# Custom CSS for better styling
st.markdown("""
<style>
.main-header {
    text-align: center;
    background: linear-gradient(135deg, #1f77b4, #4a9eff);
    padding: 25px;
    border-radius: 15px;
    margin-bottom: 20px;
    border: 2px solid #0066cc;
    box-shadow: 0 4px 8px rgba(0,0,0,0.1);
}
.main-header h1 {
    color: #ffffff;
    font-size: 32px;
    font-weight: bold;
    margin-bottom: 10px;
    text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
}
.store-info {
    text-align: center;
    font-size: 18px;
    margin-bottom: 8px;
    color: #ffffff;
    font-weight: 500;
    text-shadow: 1px 1px 2px rgba(0,0,0,0.2);
}
.bill-table {
    font-family: monospace;
}
.total-amount {
    font-size: 24px;
    font-weight: bold;
    color: #1f77b4;
}
</style>
""", unsafe_allow_html=True)

# Store Header
st.markdown(f"""
<div class="main-header">
    <h1>🛒 {STORE_CONFIG["name"]}</h1>
    <div class="store-info">{STORE_CONFIG["address"]}</div>
    <div class="store-info">{STORE_CONFIG["phone"]}</div>
</div>
""", unsafe_allow_html=True)

# Navigation Tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs(["📝 Create Bill", "📊 View Bills", "💰 Paid Bills", "⏳ Pending Bills", "💸 Manage Payments"])

with tab1:
    st.header("Create New Bill")
    
    # Customer Information Section
    st.subheader("Customer Information")
    col1, col2 = st.columns(2)
    
    with col1:
        customer_name = st.text_input(
            "Customer Name", 
            value=st.session_state.customer_name,
            placeholder="Enter customer name"
        )
        st.session_state.customer_name = customer_name
    
    with col2:
        customer_phone = st.text_input(
            "Phone Number", 
            value=st.session_state.customer_phone,
            placeholder="Enter phone number"
        )
        st.session_state.customer_phone = customer_phone
    
    st.divider()
    
    # Add Items Section
    st.subheader("Add Items")
    
    with st.form("add_item_form", clear_on_submit=True):
        col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
        
        with col1:
            item_name = st.text_input("Item Name", placeholder="Enter item name")
        
        with col2:
            quantity = st.number_input("Quantity", min_value=0.0, step=0.001, format="%.3f")
        
        with col3:
            rate = st.number_input("Rate", min_value=0.0, step=0.01, format="%.2f")
        
        with col4:
            submitted = st.form_submit_button("Add Item", use_container_width=True, type="primary")
        
        if submitted:
            # Validate inputs
            if not item_name.strip():
                st.error("Please enter item name")
            elif quantity <= 0:
                st.error("Quantity must be positive")
            elif rate < 0:
                st.error("Rate cannot be negative")
            else:
                new_item = BillItem(name=item_name.strip(), quantity=quantity, rate=rate)
                st.session_state.current_items.append(new_item)
                st.success(f"Added {item_name} to bill!")
                st.rerun()
    
    # Display Current Items
    if st.session_state.current_items:
        st.subheader("Bill Items")
        
        # Create items table
        items_data = []
        total_amount = 0
        
        for i, item in enumerate(st.session_state.current_items):
            qty_display = f"{item.quantity:,.3f}" if item.quantity % 1 else f"{item.quantity:,.0f}"
            items_data.append({
                "S.No": i + 1,
                "Item": item.name,
                "Qty": qty_display,
                "Rate": f"₹{item.rate:,.2f}",
                "Amount": f"₹{item.amount:,.2f}"
            })
            total_amount += item.amount
        
        # Display items with remove option
        for i, (item, item_data) in enumerate(zip(st.session_state.current_items, items_data)):
            col1, col2, col3, col4, col5, col6 = st.columns([0.5, 3, 1, 1, 1.2, 1])
            
            with col1:
                st.write(item_data["S.No"])
            with col2:
                st.write(item_data["Item"])
            with col3:
                st.write(item_data["Qty"])
            with col4:
                st.write(item_data["Rate"])
            with col5:
                st.write(item_data["Amount"])
            with col6:
                if st.button("🗑️", key=f"remove_{i}", help="Remove item"):
                    st.session_state.current_items.pop(i)
                    st.rerun()
        
        st.divider()
        
        # Total amount
        st.markdown(f'<p class="total-amount">Total Amount: ₹{total_amount:,.2f}</p>', unsafe_allow_html=True)
        
        # Action buttons
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col1:
            if st.button("💾 Save Bill", type="primary", use_container_width=True):
                if st.session_state.current_items:
                    bill = st.session_state.bill_service.create_bill(
                        customer_name=st.session_state.customer_name,
                        customer_phone=st.session_state.customer_phone,
                        items=st.session_state.current_items
                    )
                    if bill:
                        st.success(f"Bill #{bill.bill_number} saved successfully!")
                        # Ask if user wants to clear form
                        if st.button("Clear form for new bill?"):
                            st.session_state.current_items = []
                            st.session_state.customer_name = ""
                            st.session_state.customer_phone = ""
                            st.rerun()
                    else:
                        st.error("Failed to save bill")
        
        with col2:
            if st.button("🖨️ Print Preview", use_container_width=True):
                # Create temporary bill for preview
                temp_bill = Bill(
                    bill_number=st.session_state.bill_service.get_next_bill_number(),
                    date=datetime.now().isoformat(),
                    customer_name=st.session_state.customer_name,
                    customer_phone=st.session_state.customer_phone,
                    items=st.session_state.current_items
                )
                
                bill_text = st.session_state.bill_service.generate_bill_text(temp_bill)
                
                with st.expander("📄 Bill Preview & Print Options", expanded=True):
                    st.code(bill_text, language=None)
                    
                    # Print options
                    st.subheader("Print Options")
                    col_print1, col_print2, col_print3 = st.columns(3)
                    
                    with col_print1:
                        if st.button("🖨️ Print to External Printer", use_container_width=True, type="primary"):
                            if st.session_state.bill_service.print_to_external_printer(temp_bill):
                                st.success("✅ Bill sent to printer!")
                            else:
                                st.error("❌ Failed to print")
                    
                    with col_print2:
                        # Browser print option
                        html_content = st.session_state.bill_service.print_bill_browser(temp_bill)
                        st.download_button(
                            label="🌐 Print via Browser",
                            data=html_content,
                            file_name=f"bill_{temp_bill.bill_number}_print.html",
                            mime="text/html",
                            use_container_width=True,
                            help="Download HTML file and open to print"
                        )
                    
                    with col_print3:
                        # Download text version
                        filename = f"bill_{temp_bill.bill_number}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
                        st.download_button(
                            label="📥 Download Bill",
                            data=bill_text,
                            file_name=filename,
                            mime="text/plain",
                            use_container_width=True
                        )
                    
                    # Payment Status Section
                    st.divider()
                    st.subheader("💰 Payment Status")
                    col_pay1, col_pay2 = st.columns(2)
                    
                    with col_pay1:
                        if st.button("💰 Mark as PAID", use_container_width=True, type="primary"):
                            # Save bill first with paid status
                            temp_bill.payment_status = "paid"
                            temp_bill.payment_date = datetime.now().isoformat()
                            
                            bill = st.session_state.bill_service.create_bill(
                                customer_name=st.session_state.customer_name,
                                customer_phone=st.session_state.customer_phone,
                                items=st.session_state.current_items
                            )
                            if bill:
                                st.session_state.bill_service.mark_as_paid(bill.bill_number)
                                st.success(f"✅ Bill #{bill.bill_number} marked as PAID!")
                                st.session_state.current_items = []
                                st.session_state.customer_name = ""
                                st.session_state.customer_phone = ""
                                st.rerun()
                    
                    with col_pay2:
                        if st.button("⏳ Mark as PENDING", use_container_width=True, type="secondary"):
                            # Save bill with pending status (default)
                            bill = st.session_state.bill_service.create_bill(
                                customer_name=st.session_state.customer_name,
                                customer_phone=st.session_state.customer_phone,
                                items=st.session_state.current_items
                            )
                            if bill:
                                st.warning(f"⏳ Bill #{bill.bill_number} marked as PENDING!")
                                st.session_state.current_items = []
                                st.session_state.customer_name = ""
                                st.session_state.customer_phone = ""
                                st.rerun()
        
        with col3:
            if st.button("🗑️ Clear All Items", type="secondary", use_container_width=True):
                st.session_state.current_items = []
                st.session_state.customer_name = ""
                st.session_state.customer_phone = ""
                st.rerun()
    
    else:
        st.info("No items added yet. Use the form above to add items to your bill.")

with tab2:
    st.header("📊 View Bills")
    
    # Load and display bills
    bills = st.session_state.bill_service.load_bills()
    
    if bills:
        # Bills summary
        st.metric(
            label="Total Bills", 
            value=len(bills),
            help="Total number of bills in the system"
        )
        
        # Display bills
        for bill in bills:
            bill_date = datetime.fromisoformat(bill.date) if isinstance(bill.date, str) else bill.date
            
            with st.expander(
                f"Bill #{bill.bill_number} - {bill_date.strftime('%d/%m/%Y %H:%M')} - ₹{bill.total:,.2f}",
                expanded=False
            ):
                # Bill details
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Bill Number:** {bill.bill_number}")
                    st.write(f"**Date:** {bill_date.strftime('%d/%m/%Y %H:%M:%S')}")
                
                with col2:
                    st.write(f"**Customer:** {bill.customer_name or 'N/A'}")
                    st.write(f"**Phone:** {bill.customer_phone or 'N/A'}")
                
                # Items table
                st.write("**Items:**")
                for i, item in enumerate(bill.items, 1):
                    qty_display = f"{item.quantity:,.3f}" if item.quantity % 1 else f"{item.quantity:,.0f}"
                    st.write(f"{i}. {item.name} - Qty: {qty_display} - Rate: ₹{item.rate:,.2f} - Amount: ₹{item.amount:,.2f}")
                
                st.write(f"**Total Amount: ₹{bill.total:,.2f}**")
                
                # Print and download options
                st.subheader("Print & Download Options")
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    if st.button(f"🖨️ External Printer", key=f"ext_print_{bill.bill_number}"):
                        if st.session_state.bill_service.print_to_external_printer(bill):
                            st.success("✅ Bill sent to printer!")
                        else:
                            st.error("❌ Failed to print")
                
                with col2:
                    if st.button(f"📋 Preview Bill", key=f"preview_{bill.bill_number}"):
                        bill_text = st.session_state.bill_service.generate_bill_text(bill)
                        st.code(bill_text, language=None)
                
                with col3:
                    bill_text = st.session_state.bill_service.generate_bill_text(bill)
                    filename = f"bill_{bill.bill_number}_{bill_date.strftime('%Y%m%d_%H%M%S')}.txt"
                    
                    st.download_button(
                        label="📥 Download",
                        data=bill_text,
                        file_name=filename,
                        mime="text/plain",
                        key=f"dl_btn_{bill.bill_number}",
                        use_container_width=True
                    )
                
                with col4:
                    if st.button(f"🗑️ Delete Bill", key=f"delete_{bill.bill_number}", type="secondary"):
                        if st.session_state.bill_service.delete_bill(bill.bill_number):
                            st.success(f"🗑️ Bill #{bill.bill_number} deleted successfully!")
                            st.rerun()
                        else:
                            st.error("❌ Failed to delete bill")
                
                # Browser print option
                html_content = st.session_state.bill_service.print_bill_browser(bill)
                st.download_button(
                    label=f"🌐 Print via Browser (Bill #{bill.bill_number})",
                    data=html_content,
                    file_name=f"bill_{bill.bill_number}_print.html",
                    mime="text/html",
                    key=f"html_print_{bill.bill_number}",
                    help="Download HTML file and open to print"
                )
    
    else:
        st.info("No bills found. Create your first bill using the 'Create Bill' tab.")

with tab3:
    st.header("💰 Paid Bills")
    
    # Load and display paid bills
    paid_bills = st.session_state.bill_service.get_bills_by_status("paid")
    
    if paid_bills:
        # Paid bills summary
        total_paid_amount = sum(bill.total for bill in paid_bills)
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric(
                label="Total Paid Bills", 
                value=len(paid_bills),
                help="Number of bills that have been paid"
            )
        with col2:
            st.metric(
                label="Total Paid Amount", 
                value=f"₹{total_paid_amount:,.2f}",
                help="Total amount received from paid bills"
            )
        
        # Display paid bills
        for bill in paid_bills:
            bill_date = datetime.fromisoformat(bill.date) if isinstance(bill.date, str) else bill.date
            payment_date = datetime.fromisoformat(bill.payment_date) if bill.payment_date else None
            
            with st.expander(
                f"✅ Bill #{bill.bill_number} - {bill_date.strftime('%d/%m/%Y')} - ₹{bill.total:,.2f} - PAID",
                expanded=False
            ):
                # Bill details
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Bill Number:** {bill.bill_number}")
                    st.write(f"**Bill Date:** {bill_date.strftime('%d/%m/%Y %H:%M')}")
                    st.write(f"**Payment Date:** {payment_date.strftime('%d/%m/%Y %H:%M') if payment_date else 'N/A'}")
                
                with col2:
                    st.write(f"**Customer:** {bill.customer_name or 'N/A'}")
                    st.write(f"**Phone:** {bill.customer_phone or 'N/A'}")
                    st.write(f"**Status:** ✅ PAID")
                
                # Items summary
                st.write("**Items:**")
                for i, item in enumerate(bill.items, 1):
                    qty_display = f"{item.quantity:,.3f}" if item.quantity % 1 else f"{item.quantity:,.0f}"
                    st.write(f"{i}. {item.name} - Qty: {qty_display} - Rate: ₹{item.rate:,.2f} - Amount: ₹{item.amount:,.2f}")
                
                st.write(f"**Total Amount: ₹{bill.total:,.2f}**")
                
                # Actions
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    if st.button(f"⏳ Mark as Pending", key=f"pending_{bill.bill_number}"):
                        if st.session_state.bill_service.mark_as_pending(bill.bill_number):
                            st.success("Bill moved to pending!")
                            st.rerun()
                
                with col2:
                    if st.button(f"🖨️ Print", key=f"print_paid_{bill.bill_number}"):
                        if st.session_state.bill_service.print_to_external_printer(bill):
                            st.success("✅ Bill sent to printer!")
                        else:
                            st.error("❌ Failed to print")
                
                with col3:
                    bill_text = st.session_state.bill_service.generate_bill_text(bill)
                    filename = f"bill_{bill.bill_number}_{bill_date.strftime('%Y%m%d')}.txt"
                    st.download_button(
                        label="📥 Download",
                        data=bill_text,
                        file_name=filename,
                        mime="text/plain",
                        key=f"dl_paid_{bill.bill_number}"
                    )
                
                with col4:
                    if st.button(f"🗑️ Delete", key=f"delete_paid_{bill.bill_number}", type="secondary"):
                        if st.session_state.bill_service.delete_bill(bill.bill_number):
                            st.success(f"🗑️ Bill #{bill.bill_number} deleted successfully!")
                            st.rerun()
                        else:
                            st.error("❌ Failed to delete bill")
    
    else:
        st.info("No paid bills found. Bills marked as paid will appear here.")

with tab4:
    st.header("⏳ Pending Bills")
    
    # Load and display pending and partially paid bills
    pending_bills = st.session_state.bill_service.get_bills_by_status(["pending", "partial"])
    
    if pending_bills:
        # Pending bills summary
        total_pending_amount = sum(bill.get_pending_amount() for bill in pending_bills)
        total_bills_amount = sum(bill.total for bill in pending_bills)
        total_paid_amount = sum(bill.paid_amount for bill in pending_bills)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(
                label="Total Pending Bills", 
                value=len(pending_bills),
                help="Number of bills awaiting payment"
            )
        with col2:
            st.metric(
                label="Total Pending Amount", 
                value=f"₹{total_pending_amount:,.2f}",
                help="Total amount still awaiting payment"
            )
        with col3:
            st.metric(
                label="Already Paid", 
                value=f"₹{total_paid_amount:,.2f}",
                help="Total amount already paid for these bills"
            )
        
        # Display pending bills
        for bill in pending_bills:
            bill_date = datetime.fromisoformat(bill.date) if isinstance(bill.date, str) else bill.date
            pending_amount = bill.get_pending_amount()
            
            # Different styling for partial vs pending
            if bill.payment_status == "partial":
                status_emoji = "🔶"
                status_text = "PARTIAL"
                status_color = "#FFA500"
            else:
                status_emoji = "⏳"
                status_text = "PENDING"
                status_color = "#FF4444"
            
            with st.expander(
                f"{status_emoji} Bill #{bill.bill_number} - {bill_date.strftime('%d/%m/%Y')} - ₹{pending_amount:,.2f} remaining - {status_text}",
                expanded=False
            ):
                # Bill details
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Bill Number:** {bill.bill_number}")
                    st.write(f"**Bill Date:** {bill_date.strftime('%d/%m/%Y %H:%M')}")
                    st.write(f"**Days Pending:** {(datetime.now() - bill_date).days} days")
                
                with col2:
                    st.write(f"**Customer:** {bill.customer_name or 'N/A'}")
                    st.write(f"**Phone:** {bill.customer_phone or 'N/A'}")
                    st.write(f"**Status:** {status_emoji} {status_text}")
                
                # Payment information
                if bill.payment_status == "partial":
                    st.markdown(f"""
                    **Payment Summary:**
                    - Total Bill: ₹{bill.total:,.2f}
                    - Paid Amount: ₹{bill.paid_amount:,.2f}
                    - **Remaining: ₹{pending_amount:,.2f}**
                    """)
                    
                    if bill.payment_history:
                        st.write("**Payment History:**")
                        for payment in reversed(bill.payment_history):
                            st.write(f"• {payment['date']}: ₹{payment['amount']:.2f}")
                
                # Items summary
                st.write("**Items:**")
                for i, item in enumerate(bill.items, 1):
                    qty_display = f"{item.quantity:,.3f}" if item.quantity % 1 else f"{item.quantity:,.0f}"
                    st.write(f"{i}. {item.name} - Qty: {qty_display} - Rate: ₹{item.rate:,.2f} - Amount: ₹{item.amount:,.2f}")
                
                st.write(f"**Total Amount: ₹{bill.total:,.2f}**")
                
                # Actions
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    if st.button(f"💰 Mark as Paid", key=f"paid_{bill.bill_number}", type="primary"):
                        # Mark as fully paid and record final payment if needed
                        if bill.payment_status == "partial":
                            remaining = bill.get_pending_amount()
                            if remaining > 0:
                                bill.payment_history.append({
                                    "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                    "amount": remaining
                                })
                                bill.paid_amount = bill.total
                        
                        if st.session_state.bill_service.mark_as_paid(bill.bill_number):
                            st.success("✅ Bill marked as paid!")
                            st.rerun()
                
                with col2:
                    if st.button(f"🖨️ Print", key=f"print_pending_{bill.bill_number}"):
                        if st.session_state.bill_service.print_to_external_printer(bill):
                            st.success("✅ Bill sent to printer!")
                        else:
                            st.error("❌ Failed to print")
                
                with col3:
                    bill_text = st.session_state.bill_service.generate_bill_text(bill)
                    filename = f"bill_{bill.bill_number}_{bill_date.strftime('%Y%m%d')}.txt"
                    st.download_button(
                        label="📥 Download",
                        data=bill_text,
                        file_name=filename,
                        mime="text/plain",
                        key=f"dl_pending_{bill.bill_number}"
                    )
                
                with col4:
                    if st.button(f"🗑️ Delete", key=f"delete_pending_{bill.bill_number}", type="secondary"):
                        if st.session_state.bill_service.delete_bill(bill.bill_number):
                            st.success(f"🗑️ Bill #{bill.bill_number} deleted successfully!")
                            st.rerun()
                        else:
                            st.error("❌ Failed to delete bill")
    
    else:
        st.info("No pending bills found. Bills marked as pending will appear here.")

with tab5:
    st.header("💸 Manage Payments")
    
    col1, col2 = st.columns([2, 3])
    
    with col1:
        st.subheader("Search Bill")
        search_bill = st.number_input("Enter Bill Number", min_value=1, step=1, value=1)
        
        if st.button("🔍 Load Bill", type="primary"):
            bill = st.session_state.bill_service.load_bill(search_bill)
            if bill:
                st.session_state.selected_bill = bill
                st.success(f"✅ Bill #{search_bill} loaded!")
            else:
                st.error(f"❌ Bill #{search_bill} not found!")
                if 'selected_bill' in st.session_state:
                    del st.session_state.selected_bill
    
    with col2:
        if 'selected_bill' in st.session_state:
            bill = st.session_state.selected_bill
            total_amount = bill.total
            pending_amount = bill.get_pending_amount()
            
            st.subheader(f"Bill #{bill.bill_number} - {bill.customer_name}")
            
            # Payment metrics
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Amount", f"₹{total_amount:.2f}")
            with col2:
                st.metric("Paid Amount", f"₹{bill.paid_amount:.2f}")
            with col3:
                st.metric("Pending Amount", f"₹{pending_amount:.2f}")
            
            # Payment status indicator
            if bill.payment_status == "paid":
                st.success("✅ PAID IN FULL")
            elif bill.payment_status == "partial":
                st.warning(f"🔶 PARTIALLY PAID - ₹{pending_amount:.2f} remaining")
            else:
                st.error("⏳ PENDING PAYMENT")
            
            # Record payment section
            if pending_amount > 0:
                st.subheader("📝 Record Payment")
                
                col1, col2 = st.columns(2)
                with col1:
                    payment_amount = st.number_input(
                        f"Payment Amount (Max: ₹{pending_amount:.2f})", 
                        min_value=0.01, 
                        max_value=float(pending_amount), 
                        value=min(100.0, float(pending_amount)),
                        step=0.01,
                        format="%.2f"
                    )
                
                with col2:
                    if st.button("💰 Record Payment", type="primary"):
                        if st.session_state.bill_service.record_payment(search_bill, payment_amount):
                            st.success(f"✅ Payment of ₹{payment_amount:.2f} recorded successfully!")
                            # Reload the bill to show updated information
                            updated_bill = st.session_state.bill_service.load_bill(search_bill)
                            if updated_bill:
                                st.session_state.selected_bill = updated_bill
                            st.rerun()
                        else:
                            st.error("❌ Failed to record payment")
            
            # Payment History
            if bill.payment_history:
                st.subheader("📊 Payment History")
                
                total_payments = 0
                for i, payment in enumerate(reversed(bill.payment_history), 1):
                    payment_date = payment['date']
                    payment_amt = payment['amount']
                    total_payments += payment_amt
                    
                    col1, col2 = st.columns([2, 1])
                    with col1:
                        st.write(f"**{i}.** {payment_date}")
                    with col2:
                        st.write(f"₹{payment_amt:.2f}")
                
                st.divider()
                st.write(f"**Total Payments Made: ₹{total_payments:.2f}**")
            
            # Bill Items
            with st.expander("📦 Bill Items"):
                for i, item in enumerate(bill.items, 1):
                    qty_display = f"{item.quantity:,.3f}" if item.quantity % 1 else f"{item.quantity:,.0f}"
                    st.write(f"{i}. **{item.name}** - Qty: {qty_display} - Rate: ₹{item.rate:,.2f} - Amount: ₹{item.amount:,.2f}")
        else:
            st.info("👆 Enter a bill number and click 'Load Bill' to manage payments")

# Footer
st.divider()
st.markdown(
    """
    <div style='text-align: center; color: #666; margin-top: 50px;'>
        <small>🧾 Billing Software for NARESH KUMAR GRAIN MERCHANT</small><br>
        <small>Built with Streamlit | All features from the desktop application</small>
    </div>
    """, 
    unsafe_allow_html=True
)