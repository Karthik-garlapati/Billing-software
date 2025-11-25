# 🧾 NARESH KUMAR GRAIN MERCHANT - Billing Software

A modern web-based billing application built with Streamlit for **NARESH KUMAR GRAIN MERCHANT**.

## 🚀 Live Demo
**[Deploy on Streamlit Cloud →](https://streamlit.io/)**

## ✨ Features

### 📝 **Bill Management**
- Create professional bills with itemized details
- Customer information tracking (name & phone)
- Automatic bill numbering system
- Real-time total calculations

### 💰 **Payment Tracking**
- **Full Payment Support**: Mark bills as paid/pending
- **Partial Payment Support**: Record partial payments with complete history
- Payment status tracking: Pending → Partial → Paid
- Detailed payment history with timestamps
- Remaining balance calculations

### 🖨️ **Printing Options**
- **External Printer Support**: Direct printing to system printers
- **Browser Printing**: HTML formatted bills for web printing
- **Download Bills**: Save as text files
- Cross-platform compatibility (Windows/Mac/Linux)

### 📊 **Bill Organization**
- **View All Bills**: Complete bill history with search
- **Paid Bills**: Filter and view completed transactions
- **Pending Bills**: Track outstanding payments (including partial)
- **Payment Management**: Dedicated interface for recording payments

### 🗂️ **Data Management**
- JSON-based storage system
- Individual bill files for data integrity
- Bill deletion with confirmation
- Automatic data persistence

## 📦 Installation & Setup

### **Local Development:**
```bash
# Clone the repository
git clone https://github.com/yourusername/naresh-kumar-billing

# Navigate to project directory
cd naresh-kumar-billing

# Install dependencies
pip install -r requirements.txt

# Run the application
streamlit run streamlit_billing_app.py
```

### **Streamlit Cloud Deployment:**
1. Upload files to GitHub repository
2. Connect to [Streamlit Cloud](https://streamlit.io/)
3. Deploy with main file: `streamlit_billing_app.py`

## 📁 Files to Upload to GitHub

**Essential Files:**
- `streamlit_billing_app.py` - Main application
- `requirements.txt` - Dependencies
- `README.md` - This documentation
- `.gitignore` - Git ignore file

**Note:** The `bills/` directory will be automatically created when the app runs.

## 🎯 Usage Guide

### **Creating Bills:**
1. Go to "📝 Create Bill" tab
2. Enter customer details
3. Add items with quantity and rates
4. Generate and print bill

### **Managing Payments:**
1. Use "💸 Manage Payments" tab
2. Search bill by number
3. Record partial or full payments
4. Track payment history

### **Viewing Bills:**
- **📊 View Bills**: See all bills with search and filter
- **💰 Paid Bills**: View completed transactions
- **⏳ Pending Bills**: Track outstanding payments

## 🏪 Store Information
- **Name**: NARESH KUMAR GRAIN MERCHANT
- **Address**: Shankerpally, Gunj road
- **Phone**: 9441178278

## 🛠️ Technical Stack
- **Framework**: Streamlit
- **Language**: Python 3.7+
- **Data Storage**: JSON files
- **Styling**: Custom CSS with responsive design

## 📱 Cross-Platform Support
- Web browsers (Chrome, Firefox, Safari, Edge)
- Mobile responsive design
- Desktop and tablet compatibility

## 📈 Bill Status System
- 🔴 **Pending**: No payment received
- 🔶 **Partial**: Some payment received  
- 🟢 **Paid**: Fully paid

## 🚀 Deployment Instructions

### **For GitHub + Streamlit Cloud:**

1. **Prepare Files:**
   ```
   your-repo/
   ├── streamlit_billing_app.py
   ├── requirements.txt
   ├── README.md
   └── .gitignore
   ```

2. **Upload to GitHub:**
   ```bash
   git add .
   git commit -m "Initial billing app commit"
   git push origin main
   ```

3. **Deploy to Streamlit Cloud:**
   - Go to [share.streamlit.io](https://share.streamlit.io)
   - Connect your GitHub repository
   - Set main file as: `streamlit_billing_app.py`
   - Deploy!

## 💡 Support
For support and questions, please create an issue in the GitHub repository.

---
**Built with ❤️ using Streamlit for NARESH KUMAR GRAIN MERCHANT**
