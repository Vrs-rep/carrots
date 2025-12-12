import tkinter as tk
from tkinter import messagebox, ttk
from database.db import execute_query, fetch_query, fetch_one
from datetime import datetime
import uuid

bills_tree = None

def bills_page(parent):
    global bills_tree
    
    for widget in parent.winfo_children():
        widget.destroy()
    
    frame = ttk.Frame(parent)
    frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    title_frame = ttk.Frame(frame)
    title_frame.pack(fill=tk.X, pady=10)
    
    title_label = ttk.Label(title_frame, text="Bill Management", font=("Segoe UI", 16, "bold"))
    title_label.pack(side=tk.LEFT)
    
    filter_frame = ttk.Frame(frame)
    filter_frame.pack(fill=tk.X, pady=5)
    
    ttk.Label(filter_frame, text="Type:").pack(side=tk.LEFT, padx=5)
    type_var = tk.StringVar(value="All")
    type_combo = ttk.Combobox(filter_frame, textvariable=type_var, values=['All', 'Sales', 'Purchase'], width=12)
    type_combo.pack(side=tk.LEFT, padx=5)
    
    ttk.Label(filter_frame, text="Status:").pack(side=tk.LEFT, padx=5)
    status_var = tk.StringVar(value="All")
    status_combo = ttk.Combobox(filter_frame, textvariable=status_var, values=['All', 'Completed', 'Pending', 'Cancelled'], width=12)
    status_combo.pack(side=tk.LEFT, padx=5)
    
    ttk.Label(filter_frame, text="Search:").pack(side=tk.LEFT, padx=5)
    search_var = tk.StringVar()
    search_entry = ttk.Entry(filter_frame, textvariable=search_var, width=20)
    search_entry.pack(side=tk.LEFT, padx=5)
    
    def apply_filter():
        refresh_bills_list(bills_tree, type_var.get(), status_var.get(), search_var.get())
    
    ttk.Button(filter_frame, text="Filter", command=apply_filter).pack(side=tk.LEFT, padx=5)
    ttk.Button(filter_frame, text="Clear", command=lambda: [type_var.set("All"), status_var.set("All"), search_var.set(""), refresh_bills_list(bills_tree)]).pack(side=tk.LEFT, padx=5)
    
    button_frame = ttk.Frame(frame)
    button_frame.pack(fill=tk.X, pady=10)
    
    ttk.Button(button_frame, text="New Sales Bill", command=lambda: show_new_bill_dialog(parent, 'Sales')).pack(side=tk.LEFT, padx=5)
    ttk.Button(button_frame, text="New Purchase Bill", command=lambda: show_new_bill_dialog(parent, 'Purchase')).pack(side=tk.LEFT, padx=5)
    ttk.Button(button_frame, text="View Bill", command=lambda: view_bill_details(bills_tree)).pack(side=tk.LEFT, padx=5)
    ttk.Button(button_frame, text="Add Payment", command=lambda: add_payment_dialog(bills_tree)).pack(side=tk.LEFT, padx=5)
    ttk.Button(button_frame, text="Cancel Bill", command=lambda: cancel_bill(bills_tree)).pack(side=tk.LEFT, padx=5)
    ttk.Button(button_frame, text="Refresh", command=lambda: refresh_bills_list(bills_tree)).pack(side=tk.LEFT, padx=5)
    
    tree_frame = ttk.Frame(frame)
    tree_frame.pack(fill=tk.BOTH, expand=True)
    
    columns = ('ID', 'Bill #', 'Type', 'Customer/Supplier', 'Employee', 'Date', 'Total', 'Paid', 'Outstanding', 'Status')
    bills_tree = ttk.Treeview(tree_frame, columns=columns, height=15, show='headings')
    
    col_widths = {'ID': 40, 'Bill #': 120, 'Type': 70, 'Customer/Supplier': 130, 'Employee': 90,
                  'Date': 90, 'Total': 90, 'Paid': 90, 'Outstanding': 90, 'Status': 80}
    
    for col in columns:
        bills_tree.column(col, width=col_widths.get(col, 100), anchor='center')
        bills_tree.heading(col, text=col)
    
    scrollbar_y = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=bills_tree.yview)
    bills_tree.configure(yscrollcommand=scrollbar_y.set)
    
    bills_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
    
    bills_tree.bind('<Double-1>', lambda e: view_bill_details(bills_tree))
    
    refresh_bills_list(bills_tree)
    
    status_frame = ttk.Frame(frame)
    status_frame.pack(fill=tk.X, pady=5)
    
    today = datetime.now().date()
    today_sales = fetch_query("SELECT COALESCE(SUM(total_amount), 0) FROM bills WHERE bill_type='Sales' AND DATE(bill_date)=?", (today,))[0][0]
    today_purchases = fetch_query("SELECT COALESCE(SUM(total_amount), 0) FROM bills WHERE bill_type='Purchase' AND DATE(bill_date)=?", (today,))[0][0]
    ttk.Label(status_frame, text=f"Today's Sales: {today_sales:,.2f} | Today's Purchases: {today_purchases:,.2f}").pack(side=tk.LEFT)

def refresh_bills_list(tree, bill_type="All", status="All", search=""):
    if tree is None:
        return
        
    for item in tree.get_children():
        tree.delete(item)
    
    query = """
        SELECT b.id, b.bill_number, b.bill_type, 
               CASE WHEN b.bill_type = 'Sales' THEN COALESCE(c.name, 'Walk-in')
                    ELSE COALESCE(s.name, 'Unknown') END as party,
               COALESCE(e.name, 'N/A') as employee,
               b.bill_date, b.total_amount, b.paid_amount, b.outstanding_amount, b.status
        FROM bills b
        LEFT JOIN customers c ON b.customer_id = c.id
        LEFT JOIN suppliers s ON b.supplier_id = s.id
        LEFT JOIN employees e ON b.employee_id = e.id
        WHERE 1=1
    """
    params = []
    
    if bill_type and bill_type != "All":
        query += " AND b.bill_type = ?"
        params.append(bill_type)
    
    if status and status != "All":
        query += " AND b.status = ?"
        params.append(status)
    
    if search:
        query += " AND (b.bill_number LIKE ? OR c.name LIKE ? OR s.name LIKE ?)"
        search_pattern = f"%{search}%"
        params.extend([search_pattern, search_pattern, search_pattern])
    
    query += " ORDER BY b.bill_date DESC, b.id DESC LIMIT 200"
    
    bills = fetch_query(query, tuple(params)) if params else fetch_query(query)
    
    for bill in bills:
        formatted = (
            bill[0], bill[1], bill[2], bill[3], bill[4], bill[5],
            f"{bill[6]:,.2f}", f"{bill[7]:,.2f}", f"{bill[8]:,.2f}", bill[9]
        )
        tree.insert('', 'end', values=formatted)

def get_or_create_customer(name, phone=None, email=None, address=None, city=None):
    if not name or name.strip() == "":
        return None
    
    name = name.strip()
    
    if phone and phone.strip():
        existing = fetch_one("SELECT id FROM customers WHERE phone = ?", (phone.strip(),))
        if existing:
            return existing[0]
    
    existing = fetch_one("SELECT id FROM customers WHERE LOWER(name) = LOWER(?)", (name,))
    if existing:
        return existing[0]
    
    customer_id = execute_query("""
        INSERT INTO customers (name, phone, email, address, city, date_created, date_modified)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (name, phone, email, address, city, datetime.now(), datetime.now()))
    
    return customer_id

def get_current_gold_rate(purity='22K'):
    rate = fetch_query("""
        SELECT rate_per_gram FROM gold_rates 
        WHERE purity=? AND is_active=1 
        ORDER BY rate_date DESC LIMIT 1
    """, (purity,))
    return rate[0][0] if rate else 0

def calculate_item_total(gross_weight, stone_weight, rate, making_charge_per_gram, 
                         stone_charge=0, vat_percent=0, weight_percent=100):
    net_weight = max(0, gross_weight - stone_weight)
    adjusted_weight = net_weight * (weight_percent / 100)
    gold_value = adjusted_weight * rate
    total_making_charge = adjusted_weight * making_charge_per_gram
    subtotal = gold_value + total_making_charge + stone_charge
    vat_amount = subtotal * (vat_percent / 100)
    total = subtotal + vat_amount
    return {
        'net_weight': net_weight,
        'adjusted_weight': adjusted_weight,
        'gold_value': gold_value,
        'total_making_charge': total_making_charge,
        'vat_amount': vat_amount,
        'total': total
    }

def show_new_bill_dialog(parent, bill_type):
    dialog = tk.Toplevel(parent)
    dialog.title(f"New {bill_type} Bill - Professional Invoice")
    dialog.geometry("1400x900")
    dialog.transient(parent)
    dialog.grab_set()
    
    main_canvas = tk.Canvas(dialog)
    main_scrollbar = ttk.Scrollbar(dialog, orient="vertical", command=main_canvas.yview)
    scrollable_main = ttk.Frame(main_canvas)
    
    scrollable_main.bind("<Configure>", lambda e: main_canvas.configure(scrollregion=main_canvas.bbox("all")))
    main_canvas.create_window((0, 0), window=scrollable_main, anchor="nw")
    main_canvas.configure(yscrollcommand=main_scrollbar.set)
    
    main_canvas.pack(side="left", fill="both", expand=True)
    main_scrollbar.pack(side="right", fill="y")
    
    main_frame = ttk.Frame(scrollable_main, padding=10)
    main_frame.pack(fill=tk.BOTH, expand=True)
    
    header_row = ttk.Frame(main_frame)
    header_row.pack(fill=tk.X, pady=5)
    
    ttk.Label(header_row, text=f"NEW {bill_type.upper()} INVOICE", font=("Segoe UI", 16, "bold")).pack(side=tk.LEFT)
    
    gold_rate = get_current_gold_rate('22K')
    ttk.Label(header_row, text=f"Today's Gold Rate (22K): ₹{gold_rate:,.2f}/gm", 
              font=("Segoe UI", 11, "bold"), foreground="#f39c12").pack(side=tk.RIGHT, padx=20)
    
    date_frame = ttk.Frame(header_row)
    date_frame.pack(side=tk.RIGHT, padx=20)
    ttk.Label(date_frame, text="Date:").pack(side=tk.LEFT, padx=5)
    date_entry = ttk.Entry(date_frame, width=12)
    date_entry.insert(0, datetime.now().strftime('%Y-%m-%d'))
    date_entry.pack(side=tk.LEFT)
    
    customer_details = {}
    
    if bill_type == 'Sales':
        cust_frame = ttk.LabelFrame(main_frame, text="Customer Details", padding=10)
        cust_frame.pack(fill=tk.X, pady=5)
        
        row1 = ttk.Frame(cust_frame)
        row1.pack(fill=tk.X, pady=3)
        
        ttk.Label(row1, text="Customer Name:").pack(side=tk.LEFT, padx=5)
        customer_name_var = tk.StringVar()
        customer_name_entry = ttk.Entry(row1, textvariable=customer_name_var, width=25)
        customer_name_entry.pack(side=tk.LEFT, padx=5)
        
        customers = fetch_query("SELECT id, name, phone, email, address, city FROM customers ORDER BY name")
        customer_lookup = {c[1]: {'id': c[0], 'name': c[1], 'phone': c[2], 'email': c[3], 'address': c[4], 'city': c[5]} for c in customers}
        customer_names = [c[1] for c in customers]
        
        customer_name_entry['values'] = customer_names
        customer_name_entry.configure(style='TCombobox')
        customer_combo = ttk.Combobox(row1, textvariable=customer_name_var, values=customer_names, width=25)
        customer_combo.pack_forget()
        customer_name_entry.pack_forget()
        
        customer_combo = ttk.Combobox(row1, textvariable=customer_name_var, values=customer_names, width=25)
        customer_combo.pack(side=tk.LEFT, padx=5)
        
        for child in row1.winfo_children():
            child.pack_forget()
        
        ttk.Label(row1, text="Customer Name:").pack(side=tk.LEFT, padx=5)
        customer_combo = ttk.Combobox(row1, textvariable=customer_name_var, values=['Walk-in Customer'] + customer_names, width=25)
        customer_combo.set('Walk-in Customer')
        customer_combo.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(row1, text="Phone:").pack(side=tk.LEFT, padx=15)
        customer_details['phone'] = ttk.Entry(row1, width=15)
        customer_details['phone'].pack(side=tk.LEFT, padx=5)
        
        ttk.Label(row1, text="Email:").pack(side=tk.LEFT, padx=15)
        customer_details['email'] = ttk.Entry(row1, width=20)
        customer_details['email'].pack(side=tk.LEFT, padx=5)
        
        row2 = ttk.Frame(cust_frame)
        row2.pack(fill=tk.X, pady=3)
        
        ttk.Label(row2, text="Address:").pack(side=tk.LEFT, padx=5)
        customer_details['address'] = ttk.Entry(row2, width=40)
        customer_details['address'].pack(side=tk.LEFT, padx=5)
        
        ttk.Label(row2, text="City:").pack(side=tk.LEFT, padx=15)
        customer_details['city'] = ttk.Entry(row2, width=20)
        customer_details['city'].pack(side=tk.LEFT, padx=5)
        
        def on_customer_select(event):
            selected_name = customer_name_var.get()
            if selected_name in customer_lookup:
                cust = customer_lookup[selected_name]
                customer_details['phone'].delete(0, tk.END)
                customer_details['phone'].insert(0, cust['phone'] or '')
                customer_details['email'].delete(0, tk.END)
                customer_details['email'].insert(0, cust['email'] or '')
                customer_details['address'].delete(0, tk.END)
                customer_details['address'].insert(0, cust['address'] or '')
                customer_details['city'].delete(0, tk.END)
                customer_details['city'].insert(0, cust['city'] or '')
            elif selected_name == 'Walk-in Customer':
                for field in customer_details.values():
                    field.delete(0, tk.END)
        
        customer_combo.bind('<<ComboboxSelected>>', on_customer_select)
        customer_combo.bind('<KeyRelease>', lambda e: None)
        
        party_combo = customer_combo
        party_data = {c[1]: c[0] for c in customers}
    else:
        supplier_frame = ttk.LabelFrame(main_frame, text="Supplier Details", padding=10)
        supplier_frame.pack(fill=tk.X, pady=5)
        
        row1 = ttk.Frame(supplier_frame)
        row1.pack(fill=tk.X, pady=3)
        
        ttk.Label(row1, text="Supplier:").pack(side=tk.LEFT, padx=5)
        suppliers = fetch_query("SELECT id, name, phone, gst_number FROM suppliers ORDER BY name")
        supplier_var = ttk.Combobox(row1, values=[f"{s[1]}" for s in suppliers], width=30)
        supplier_var.pack(side=tk.LEFT, padx=5)
        party_combo = supplier_var
        party_data = {s[1]: s[0] for s in suppliers}
        customer_name_var = tk.StringVar()
    
    emp_frame = ttk.Frame(main_frame)
    emp_frame.pack(fill=tk.X, pady=5)
    
    ttk.Label(emp_frame, text="Sales Person *:").pack(side=tk.LEFT, padx=5)
    employees = fetch_query("SELECT id, name FROM employees WHERE status = 'Active' ORDER BY name")
    employee_var = ttk.Combobox(emp_frame, values=[e[1] for e in employees], width=20, state='readonly')
    employee_var.pack(side=tk.LEFT, padx=5)
    employee_data = {e[1]: e[0] for e in employees}
    
    ttk.Label(emp_frame, text="Payment Mode:").pack(side=tk.LEFT, padx=20)
    payment_mode = ttk.Combobox(emp_frame, values=['Cash', 'Card', 'UPI', 'Bank Transfer', 'Cheque', 'Credit'], width=12)
    payment_mode.set('Cash')
    payment_mode.pack(side=tk.LEFT, padx=5)
    
    items_frame = ttk.LabelFrame(main_frame, text="Bill Items", padding=10)
    items_frame.pack(fill=tk.BOTH, expand=True, pady=5)
    
    add_item_frame = ttk.Frame(items_frame)
    add_item_frame.pack(fill=tk.X, pady=5)
    
    items_list = fetch_query("""
        SELECT i.id, i.name, i.price, i.quantity, COALESCE(m.name, 'N/A') as material, 
               i.weight_in_gm, i.barcode, i.stone_weight, i.making_charges, i.purity, i.description
        FROM items i
        LEFT JOIN materials m ON i.material_id = m.id
        WHERE i.is_active=1 ORDER BY i.name
    """)
    
    item_data = {}
    for i in items_list:
        key = f"{i[1]} [{i[4]}]" if i[6] is None else f"{i[1]} [{i[6]}]"
        item_data[key] = {
            'id': i[0], 'name': i[1], 'price': i[2], 'stock': i[3], 
            'material': i[4], 'weight': i[5] or 0, 'barcode': i[6],
            'stone_weight': i[7] or 0, 'making_charges': i[8] or 0,
            'purity': i[9], 'description': i[10] or ''
        }
    
    ttk.Label(add_item_frame, text="Barcode/Item:").pack(side=tk.LEFT, padx=3)
    item_combo = ttk.Combobox(add_item_frame, values=list(item_data.keys()), width=25)
    item_combo.pack(side=tk.LEFT, padx=3)
    
    ttk.Label(add_item_frame, text="Gross Wt:").pack(side=tk.LEFT, padx=3)
    gross_weight_entry = ttk.Entry(add_item_frame, width=8)
    gross_weight_entry.insert(0, "0")
    gross_weight_entry.pack(side=tk.LEFT, padx=3)
    
    ttk.Label(add_item_frame, text="Stone Wt:").pack(side=tk.LEFT, padx=3)
    stone_weight_entry = ttk.Entry(add_item_frame, width=8)
    stone_weight_entry.insert(0, "0")
    stone_weight_entry.pack(side=tk.LEFT, padx=3)
    
    ttk.Label(add_item_frame, text="Rate/gm:").pack(side=tk.LEFT, padx=3)
    rate_entry = ttk.Entry(add_item_frame, width=8)
    rate_entry.insert(0, str(gold_rate))
    rate_entry.pack(side=tk.LEFT, padx=3)
    
    ttk.Label(add_item_frame, text="MC/gm:").pack(side=tk.LEFT, padx=3)
    mc_entry = ttk.Entry(add_item_frame, width=8)
    mc_entry.insert(0, "0")
    mc_entry.pack(side=tk.LEFT, padx=3)
    
    ttk.Label(add_item_frame, text="Stone Chg:").pack(side=tk.LEFT, padx=3)
    stone_charge_entry = ttk.Entry(add_item_frame, width=8)
    stone_charge_entry.insert(0, "0")
    stone_charge_entry.pack(side=tk.LEFT, padx=3)
    
    columns = ('X', 'SL', 'Barcode', 'Item Name', 'Description', 'Gross Wt', 'Stone Wt', 
               'Net Wt', 'Stone Chg', 'Rate', 'Wt%', 'MC/Gram', 'Total MC', 'VAT', 'Total')
    items_tree = ttk.Treeview(items_frame, columns=columns, height=8, show='headings')
    
    col_widths = {'X': 30, 'SL': 30, 'Barcode': 80, 'Item Name': 120, 'Description': 100,
                  'Gross Wt': 65, 'Stone Wt': 65, 'Net Wt': 65, 'Stone Chg': 70, 
                  'Rate': 70, 'Wt%': 45, 'MC/Gram': 65, 'Total MC': 70, 'VAT': 60, 'Total': 90}
    
    for col in columns:
        items_tree.heading(col, text=col)
        items_tree.column(col, width=col_widths.get(col, 70), anchor='center')
    
    items_tree.pack(fill=tk.BOTH, expand=True, pady=5)
    
    bill_items = []
    sl_counter = [1]
    
    def on_item_select(event):
        selected = item_combo.get()
        if selected in item_data:
            info = item_data[selected]
            gross_weight_entry.delete(0, tk.END)
            gross_weight_entry.insert(0, str(info['weight']))
            stone_weight_entry.delete(0, tk.END)
            stone_weight_entry.insert(0, str(info['stone_weight']))
            mc_entry.delete(0, tk.END)
            mc_entry.insert(0, str(info['making_charges']))
    
    item_combo.bind('<<ComboboxSelected>>', on_item_select)
    
    def update_totals():
        subtotal = sum(item['total'] for item in bill_items)
        total_weight = sum(item['gross_weight'] for item in bill_items)
        total_net_weight = sum(item['net_weight'] for item in bill_items)
        total_mc = sum(item['total_mc'] for item in bill_items)
        total_stone_chg = sum(item['stone_charge'] for item in bill_items)
        total_vat = sum(item['vat'] for item in bill_items)
        
        subtotal_var.set(f"{subtotal:,.2f}")
        weight_var.set(f"{total_net_weight:.3f}")
        mc_total_var.set(f"{total_mc:,.2f}")
        vat_total_var.set(f"{total_vat:,.2f}")
        
        try:
            same_return = float(same_return_var.get() or 0)
            exchange_amt = float(exchange_var.get() or 0)
            old_gold = float(old_gold_var.get() or 0)
            discount = float(discount_var.get() or 0)
            kfc_gst = float(kfc_gst_var.get() or 0)
        except:
            same_return = exchange_amt = old_gold = discount = kfc_gst = 0
        
        bill_amount = subtotal - same_return - exchange_amt - old_gold - discount + kfc_gst
        bill_amount_var.set(f"{bill_amount:,.2f}")
    
    def add_item():
        selected = item_combo.get()
        if not selected:
            messagebox.showwarning("Warning", "Please select an item!")
            return
        
        try:
            gross_weight = float(gross_weight_entry.get() or 0)
            stone_weight = float(stone_weight_entry.get() or 0)
            rate = float(rate_entry.get() or gold_rate)
            mc_per_gram = float(mc_entry.get() or 0)
            stone_charge = float(stone_charge_entry.get() or 0)
        except ValueError:
            messagebox.showerror("Error", "Invalid numeric values!")
            return
        
        if gross_weight <= 0:
            messagebox.showwarning("Warning", "Gross weight must be positive!")
            return
        
        info = item_data.get(selected, {'id': None, 'name': selected, 'barcode': '', 'description': '', 'stock': 0})
        
        net_weight = max(0, gross_weight - stone_weight)
        weight_percent = 100
        total_mc = net_weight * mc_per_gram
        gold_value = net_weight * rate
        vat = 0
        total = gold_value + total_mc + stone_charge + vat
        
        bill_items.append({
            'item_id': info.get('id'),
            'name': info.get('name', selected),
            'barcode': info.get('barcode', ''),
            'description': info.get('description', ''),
            'gross_weight': gross_weight,
            'stone_weight': stone_weight,
            'net_weight': net_weight,
            'stone_charge': stone_charge,
            'rate': rate,
            'weight_percent': weight_percent,
            'mc_per_gram': mc_per_gram,
            'total_mc': total_mc,
            'vat': vat,
            'total': total,
            'quantity': 1
        })
        
        items_tree.insert('', 'end', values=(
            '❌', sl_counter[0], info.get('barcode', ''), info.get('name', selected)[:15],
            info.get('description', '')[:12], f"{gross_weight:.3f}", f"{stone_weight:.3f}",
            f"{net_weight:.3f}", f"{stone_charge:.0f}", f"{rate:.0f}", 
            f"{weight_percent}%", f"{mc_per_gram:.0f}", f"{total_mc:.0f}",
            f"{vat:.0f}", f"{total:,.0f}"
        ))
        
        sl_counter[0] += 1
        update_totals()
        
        item_combo.set("")
        gross_weight_entry.delete(0, tk.END)
        gross_weight_entry.insert(0, "0")
        stone_weight_entry.delete(0, tk.END)
        stone_weight_entry.insert(0, "0")
        mc_entry.delete(0, tk.END)
        mc_entry.insert(0, "0")
        stone_charge_entry.delete(0, tk.END)
        stone_charge_entry.insert(0, "0")
    
    def remove_selected():
        selected = items_tree.selection()
        if not selected:
            return
        idx = items_tree.index(selected[0])
        items_tree.delete(selected[0])
        if idx < len(bill_items):
            del bill_items[idx]
        update_totals()
    
    items_tree.bind('<Double-1>', lambda e: remove_selected())
    
    btn_frame = ttk.Frame(items_frame)
    btn_frame.pack(fill=tk.X, pady=5)
    ttk.Button(btn_frame, text="Add Item", command=add_item).pack(side=tk.LEFT, padx=5)
    ttk.Button(btn_frame, text="Remove Selected", command=remove_selected).pack(side=tk.LEFT, padx=5)
    
    totals_frame = ttk.LabelFrame(main_frame, text="Invoice Summary", padding=10)
    totals_frame.pack(fill=tk.X, pady=5)
    
    totals_left = ttk.Frame(totals_frame)
    totals_left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10)
    
    subtotal_var = tk.StringVar(value="0.00")
    weight_var = tk.StringVar(value="0.000")
    mc_total_var = tk.StringVar(value="0.00")
    vat_total_var = tk.StringVar(value="0.00")
    
    row0 = ttk.Frame(totals_left)
    row0.pack(fill=tk.X, pady=2)
    ttk.Label(row0, text="Subtotal:").pack(side=tk.LEFT)
    ttk.Label(row0, textvariable=subtotal_var, font=("Segoe UI", 10, "bold"), width=15).pack(side=tk.LEFT, padx=10)
    ttk.Label(row0, text="Net Weight:").pack(side=tk.LEFT, padx=20)
    ttk.Label(row0, textvariable=weight_var, width=10).pack(side=tk.LEFT)
    ttk.Label(row0, text="gm").pack(side=tk.LEFT)
    
    row1 = ttk.Frame(totals_left)
    row1.pack(fill=tk.X, pady=2)
    ttk.Label(row1, text="Total MC:").pack(side=tk.LEFT)
    ttk.Label(row1, textvariable=mc_total_var, width=15).pack(side=tk.LEFT, padx=10)
    ttk.Label(row1, text="Total VAT:").pack(side=tk.LEFT, padx=20)
    ttk.Label(row1, textvariable=vat_total_var, width=10).pack(side=tk.LEFT)
    
    totals_right = ttk.Frame(totals_frame)
    totals_right.pack(side=tk.RIGHT, fill=tk.BOTH, padx=10)
    
    adjustments = ttk.LabelFrame(totals_right, text="Adjustments", padding=5)
    adjustments.pack(fill=tk.X)
    
    same_return_var = tk.StringVar(value="0")
    exchange_var = tk.StringVar(value="0")
    old_gold_var = tk.StringVar(value="0")
    discount_var = tk.StringVar(value="0")
    kfc_gst_var = tk.StringVar(value="0")
    bill_amount_var = tk.StringVar(value="0.00")
    cash_received_var = tk.StringVar(value="0")
    
    adj_row1 = ttk.Frame(adjustments)
    adj_row1.pack(fill=tk.X, pady=2)
    ttk.Label(adj_row1, text="Same Return:").pack(side=tk.LEFT)
    ttk.Entry(adj_row1, textvariable=same_return_var, width=10).pack(side=tk.LEFT, padx=5)
    ttk.Label(adj_row1, text="Exchange:").pack(side=tk.LEFT, padx=10)
    ttk.Entry(adj_row1, textvariable=exchange_var, width=10).pack(side=tk.LEFT, padx=5)
    
    adj_row2 = ttk.Frame(adjustments)
    adj_row2.pack(fill=tk.X, pady=2)
    ttk.Label(adj_row2, text="Old Gold (FB):").pack(side=tk.LEFT)
    ttk.Entry(adj_row2, textvariable=old_gold_var, width=10).pack(side=tk.LEFT, padx=5)
    ttk.Label(adj_row2, text="Discount:").pack(side=tk.LEFT, padx=10)
    ttk.Entry(adj_row2, textvariable=discount_var, width=10).pack(side=tk.LEFT, padx=5)
    
    adj_row3 = ttk.Frame(adjustments)
    adj_row3.pack(fill=tk.X, pady=2)
    ttk.Label(adj_row3, text="KFC/GST/Other:").pack(side=tk.LEFT)
    ttk.Entry(adj_row3, textvariable=kfc_gst_var, width=10).pack(side=tk.LEFT, padx=5)
    
    for var in [same_return_var, exchange_var, old_gold_var, discount_var, kfc_gst_var]:
        var.trace('w', lambda *args: update_totals())
    
    final_frame = ttk.Frame(totals_frame)
    final_frame.pack(fill=tk.X, pady=10)
    
    ttk.Label(final_frame, text="BILL AMOUNT:", font=("Segoe UI", 12, "bold")).pack(side=tk.LEFT, padx=10)
    ttk.Label(final_frame, textvariable=bill_amount_var, font=("Segoe UI", 14, "bold"), 
              foreground="#28a745").pack(side=tk.LEFT)
    
    ttk.Label(final_frame, text="Cash Received:", font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=30)
    cash_entry = ttk.Entry(final_frame, textvariable=cash_received_var, width=12, font=("Segoe UI", 10))
    cash_entry.pack(side=tk.LEFT)
    
    remarks_frame = ttk.Frame(main_frame)
    remarks_frame.pack(fill=tk.X, pady=5)
    ttk.Label(remarks_frame, text="Remarks:").pack(side=tk.LEFT, padx=5)
    remarks_entry = ttk.Entry(remarks_frame, width=80)
    remarks_entry.pack(side=tk.LEFT, padx=5)
    
    def save_bill():
        if not bill_items:
            messagebox.showwarning("Warning", "Please add at least one item!")
            return
        
        employee_name = employee_var.get()
        if not employee_name:
            messagebox.showwarning("Warning", "Please select a sales person!")
            return
        
        employee_id = employee_data.get(employee_name)
        
        party_id = None
        if bill_type == 'Sales':
            customer_name = customer_name_var.get()
            if customer_name and customer_name != 'Walk-in Customer':
                party_id = party_data.get(customer_name)
                if not party_id:
                    phone = customer_details.get('phone', ttk.Entry()).get() if customer_details else None
                    email = customer_details.get('email', ttk.Entry()).get() if customer_details else None
                    address = customer_details.get('address', ttk.Entry()).get() if customer_details else None
                    city = customer_details.get('city', ttk.Entry()).get() if customer_details else None
                    party_id = get_or_create_customer(customer_name, phone, email, address, city)
        else:
            supplier_name = party_combo.get()
            party_id = party_data.get(supplier_name) if supplier_name else None
        
        try:
            same_return = float(same_return_var.get() or 0)
            exchange_amt = float(exchange_var.get() or 0)
            old_gold = float(old_gold_var.get() or 0)
            discount = float(discount_var.get() or 0)
            kfc_gst = float(kfc_gst_var.get() or 0)
            cash_received = float(cash_received_var.get() or 0)
        except ValueError:
            messagebox.showerror("Error", "Invalid amount values!")
            return
        
        subtotal = sum(item['total'] for item in bill_items)
        total_weight = sum(item['net_weight'] for item in bill_items)
        total_making = sum(item['total_mc'] for item in bill_items)
        
        total_amount = subtotal - same_return - exchange_amt - old_gold - discount + kfc_gst
        outstanding = max(0, total_amount - cash_received)
        
        bill_number = f"{'SB' if bill_type == 'Sales' else 'PB'}-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        status = 'Completed' if outstanding <= 0 else 'Pending'
        
        try:
            if bill_type == 'Sales':
                bill_id = execute_query("""
                    INSERT INTO bills (bill_number, bill_type, customer_id, employee_id, bill_date, 
                                      total_amount, total_weight, discount_amount, tax_amount, 
                                      making_charges, paid_amount, outstanding_amount, payment_mode,
                                      status, remarks, date_created, date_modified)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    bill_number, bill_type, party_id, employee_id, date_entry.get(), total_amount,
                    total_weight, discount + same_return + exchange_amt + old_gold, kfc_gst, 
                    total_making, cash_received, outstanding, payment_mode.get(), status, 
                    remarks_entry.get() or None, datetime.now(), datetime.now()
                ))
            else:
                bill_id = execute_query("""
                    INSERT INTO bills (bill_number, bill_type, supplier_id, employee_id, bill_date, 
                                      total_amount, total_weight, discount_amount, tax_amount, 
                                      making_charges, paid_amount, outstanding_amount, payment_mode,
                                      status, remarks, date_created, date_modified)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    bill_number, bill_type, party_id, employee_id, date_entry.get(), total_amount,
                    total_weight, discount, kfc_gst, total_making, cash_received, outstanding, 
                    payment_mode.get(), status, remarks_entry.get() or None, 
                    datetime.now(), datetime.now()
                ))
            
            for item in bill_items:
                execute_query("""
                    INSERT INTO bill_items (bill_id, item_id, quantity, unit_price, line_total, 
                                           weight_in_gm, gold_weight, making_charges, discount)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (bill_id, item.get('item_id'), item['quantity'], item['rate'], 
                      item['total'], item['gross_weight'], item['net_weight'], 
                      item['total_mc'], item['stone_charge']))
                
                if item.get('item_id'):
                    if bill_type == 'Sales':
                        execute_query("UPDATE items SET quantity = quantity - ? WHERE id = ?", 
                                     (item['quantity'], item['item_id']))
                    else:
                        execute_query("UPDATE items SET quantity = quantity + ? WHERE id = ?", 
                                     (item['quantity'], item['item_id']))
            
            if party_id and bill_type == 'Sales' and outstanding > 0:
                execute_query("""
                    UPDATE customers SET outstanding_balance = outstanding_balance + ?, date_modified = ?
                    WHERE id = ?
                """, (outstanding, datetime.now(), party_id))
            
            messagebox.showinfo("Success", 
                f"Bill {bill_number} created successfully!\n\n"
                f"Total: ₹{total_amount:,.2f}\n"
                f"Paid: ₹{cash_received:,.2f}\n"
                f"Outstanding: ₹{outstanding:,.2f}")
            dialog.destroy()
            if bills_tree:
                refresh_bills_list(bills_tree)
        except Exception as e:
            messagebox.showerror("Error", f"Error creating bill: {str(e)}")
    
    action_frame = ttk.Frame(main_frame)
    action_frame.pack(pady=10)
    
    ttk.Button(action_frame, text="💾 Save Bill", command=save_bill, width=15).pack(side=tk.LEFT, padx=10)
    ttk.Button(action_frame, text="🖨️ Save & Print", command=lambda: [save_bill()], width=15).pack(side=tk.LEFT, padx=10)
    ttk.Button(action_frame, text="❌ Cancel", command=dialog.destroy, width=15).pack(side=tk.LEFT, padx=10)

def view_bill_details(tree):
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("Warning", "Please select a bill to view!")
        return
    
    bill_id = tree.item(selected[0])['values'][0]
    
    bill = fetch_one("""
        SELECT b.*, c.name as customer_name, c.phone as customer_phone, c.address as customer_address,
               s.name as supplier_name, e.name as employee_name
        FROM bills b
        LEFT JOIN customers c ON b.customer_id = c.id
        LEFT JOIN suppliers s ON b.supplier_id = s.id
        LEFT JOIN employees e ON b.employee_id = e.id
        WHERE b.id = ?
    """, (bill_id,))
    
    if not bill:
        messagebox.showerror("Error", "Bill not found!")
        return
    
    bill_items_data = fetch_query("""
        SELECT bi.*, i.name as item_name, i.barcode
        FROM bill_items bi
        LEFT JOIN items i ON bi.item_id = i.id
        WHERE bi.bill_id = ?
    """, (bill_id,))
    
    dialog = tk.Toplevel()
    dialog.title(f"Bill Details - {bill['bill_number']}")
    dialog.geometry("900x700")
    
    main_frame = ttk.Frame(dialog, padding=20)
    main_frame.pack(fill=tk.BOTH, expand=True)
    
    header_frame = ttk.Frame(main_frame)
    header_frame.pack(fill=tk.X, pady=10)
    
    ttk.Label(header_frame, text=f"Invoice: {bill['bill_number']}", 
              font=("Segoe UI", 14, "bold")).pack(side=tk.LEFT)
    ttk.Label(header_frame, text=f"Status: {bill['status']}", 
              font=("Segoe UI", 12)).pack(side=tk.RIGHT)
    
    info_frame = ttk.LabelFrame(main_frame, text="Bill Information", padding=10)
    info_frame.pack(fill=tk.X, pady=10)
    
    party_name = bill['customer_name'] or bill['supplier_name'] or 'Walk-in'
    info_text = f"""
Type: {bill['bill_type']}
{'Customer' if bill['bill_type'] == 'Sales' else 'Supplier'}: {party_name}
Employee: {bill['employee_name'] or 'N/A'}
Date: {bill['bill_date']}
Payment Mode: {bill['payment_mode']}
"""
    ttk.Label(info_frame, text=info_text, justify=tk.LEFT).pack(anchor='w')
    
    items_frame = ttk.LabelFrame(main_frame, text="Items", padding=10)
    items_frame.pack(fill=tk.BOTH, expand=True, pady=10)
    
    columns = ('Item', 'Qty', 'Weight', 'Price', 'Making', 'Total')
    items_tree = ttk.Treeview(items_frame, columns=columns, height=8, show='headings')
    
    for col in columns:
        items_tree.heading(col, text=col)
        items_tree.column(col, width=120)
    
    for item in bill_items_data:
        items_tree.insert('', 'end', values=(
            item['item_name'] or 'N/A',
            item['quantity'],
            f"{item['weight_in_gm']:.3f} gm",
            f"₹{item['unit_price']:,.2f}",
            f"₹{item['making_charges'] or 0:,.2f}",
            f"₹{item['line_total']:,.2f}"
        ))
    
    items_tree.pack(fill=tk.BOTH, expand=True)
    
    totals_frame = ttk.LabelFrame(main_frame, text="Totals", padding=10)
    totals_frame.pack(fill=tk.X, pady=10)
    
    totals_text = f"""
Subtotal: ₹{bill['total_amount']:,.2f}
Discount: ₹{bill['discount_amount'] or 0:,.2f}
Tax/GST: ₹{bill['tax_amount'] or 0:,.2f}
Making Charges: ₹{bill['making_charges'] or 0:,.2f}
─────────────────────
Total: ₹{bill['total_amount']:,.2f}
Paid: ₹{bill['paid_amount']:,.2f}
Outstanding: ₹{bill['outstanding_amount']:,.2f}
"""
    ttk.Label(totals_frame, text=totals_text, font=("Courier", 10), justify=tk.LEFT).pack(anchor='w')
    
    if bill['remarks']:
        remarks_frame = ttk.LabelFrame(main_frame, text="Remarks", padding=10)
        remarks_frame.pack(fill=tk.X, pady=10)
        ttk.Label(remarks_frame, text=bill['remarks']).pack(anchor='w')
    
    ttk.Button(main_frame, text="Close", command=dialog.destroy, width=15).pack(pady=10)

def add_payment_dialog(tree):
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("Warning", "Please select a bill!")
        return
    
    bill_id = tree.item(selected[0])['values'][0]
    bill = fetch_one("SELECT * FROM bills WHERE id = ?", (bill_id,))
    
    if not bill:
        messagebox.showerror("Error", "Bill not found!")
        return
    
    if bill['outstanding_amount'] <= 0:
        messagebox.showinfo("Info", "This bill has no outstanding balance!")
        return
    
    dialog = tk.Toplevel()
    dialog.title("Add Payment")
    dialog.geometry("400x300")
    dialog.grab_set()
    
    main_frame = ttk.Frame(dialog, padding=20)
    main_frame.pack(fill=tk.BOTH, expand=True)
    
    ttk.Label(main_frame, text=f"Bill: {bill['bill_number']}", font=("Segoe UI", 12, "bold")).pack(pady=5)
    ttk.Label(main_frame, text=f"Outstanding: ₹{bill['outstanding_amount']:,.2f}", 
              font=("Segoe UI", 11)).pack(pady=5)
    
    form_frame = ttk.Frame(main_frame)
    form_frame.pack(fill=tk.X, pady=20)
    
    ttk.Label(form_frame, text="Amount:").grid(row=0, column=0, sticky='w', pady=5)
    amount_entry = ttk.Entry(form_frame, width=20)
    amount_entry.insert(0, str(bill['outstanding_amount']))
    amount_entry.grid(row=0, column=1, pady=5, padx=10)
    
    ttk.Label(form_frame, text="Payment Mode:").grid(row=1, column=0, sticky='w', pady=5)
    mode_combo = ttk.Combobox(form_frame, values=['Cash', 'Card', 'UPI', 'Bank Transfer', 'Cheque'], width=17)
    mode_combo.set('Cash')
    mode_combo.grid(row=1, column=1, pady=5, padx=10)
    
    def save_payment():
        try:
            amount = float(amount_entry.get())
        except ValueError:
            messagebox.showerror("Error", "Invalid amount!")
            return
        
        if amount <= 0:
            messagebox.showerror("Error", "Amount must be positive!")
            return
        
        if amount > bill['outstanding_amount']:
            if not messagebox.askyesno("Confirm", "Amount exceeds outstanding. Proceed anyway?"):
                return
        
        new_paid = bill['paid_amount'] + amount
        new_outstanding = max(0, bill['outstanding_amount'] - amount)
        new_status = 'Completed' if new_outstanding <= 0 else 'Pending'
        
        try:
            execute_query("""
                UPDATE bills SET paid_amount = ?, outstanding_amount = ?, status = ?, date_modified = ?
                WHERE id = ?
            """, (new_paid, new_outstanding, new_status, datetime.now(), bill_id))
            
            execute_query("""
                INSERT INTO payments (payment_type, payment_date, amount, payment_mode, 
                                     reference_type, reference_id, description, date_created)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, ('Receipt', datetime.now().date(), amount, mode_combo.get(), 
                  'Bill', bill_id, f"Payment for bill {bill['bill_number']}", datetime.now()))
            
            if bill['customer_id'] and bill['bill_type'] == 'Sales':
                execute_query("""
                    UPDATE customers SET outstanding_balance = outstanding_balance - ?, date_modified = ?
                    WHERE id = ?
                """, (amount, datetime.now(), bill['customer_id']))
            
            messagebox.showinfo("Success", f"Payment of ₹{amount:,.2f} recorded!")
            dialog.destroy()
            refresh_bills_list(tree)
        except Exception as e:
            messagebox.showerror("Error", f"Error: {str(e)}")
    
    ttk.Button(main_frame, text="Save Payment", command=save_payment, width=15).pack(pady=20)

def cancel_bill(tree):
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("Warning", "Please select a bill!")
        return
    
    bill_id = tree.item(selected[0])['values'][0]
    bill = fetch_one("SELECT * FROM bills WHERE id = ?", (bill_id,))
    
    if not bill:
        messagebox.showerror("Error", "Bill not found!")
        return
    
    if bill['status'] == 'Cancelled':
        messagebox.showinfo("Info", "Bill is already cancelled!")
        return
    
    if not messagebox.askyesno("Confirm", f"Cancel bill {bill['bill_number']}?\n\nThis will restore stock and reset customer balance."):
        return
    
    try:
        bill_items_data = fetch_query("SELECT item_id, quantity FROM bill_items WHERE bill_id = ?", (bill_id,))
        for item in bill_items_data:
            if item[0]:
                if bill['bill_type'] == 'Sales':
                    execute_query("UPDATE items SET quantity = quantity + ? WHERE id = ?", (item[1], item[0]))
                else:
                    execute_query("UPDATE items SET quantity = quantity - ? WHERE id = ?", (item[1], item[0]))
        
        if bill['customer_id'] and bill['bill_type'] == 'Sales' and bill['outstanding_amount'] > 0:
            execute_query("""
                UPDATE customers SET outstanding_balance = outstanding_balance - ?, date_modified = ?
                WHERE id = ?
            """, (bill['outstanding_amount'], datetime.now(), bill['customer_id']))
        
        execute_query("UPDATE bills SET status = 'Cancelled', date_modified = ? WHERE id = ?", 
                     (datetime.now(), bill_id))
        
        messagebox.showinfo("Success", "Bill cancelled successfully!")
        refresh_bills_list(tree)
    except Exception as e:
        messagebox.showerror("Error", f"Error: {str(e)}")
