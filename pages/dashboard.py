import tkinter as tk
from tkinter import ttk
from database.db import fetch_query
from datetime import datetime, timedelta
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

PRIMARY_COLOR = "#1e2d3d"
SECONDARY_COLOR = "#3a5068"
SUCCESS_COLOR = "#28a745"
WARNING_COLOR = "#ffc107"
INFO_COLOR = "#17a2b8"
DIAMOND_COLOR = "#9b59b6"
GOLD_COLOR = "#f39c12"

def dashboard_page(parent):
    for widget in parent.winfo_children():
        widget.destroy()
    
    main_frame = ttk.Frame(parent)
    main_frame.pack(fill=tk.BOTH, expand=True)
    
    canvas = tk.Canvas(main_frame)
    scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
    scrollable_frame = ttk.Frame(canvas)
    
    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    
    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    
    title_frame = ttk.Frame(scrollable_frame)
    title_frame.pack(fill=tk.X, padx=20, pady=10)
    
    title_label = ttk.Label(title_frame, text="Dashboard - MT GOLD LAND", font=("Segoe UI", 20, "bold"))
    title_label.pack(side=tk.LEFT)
    
    date_label = ttk.Label(title_frame, text=datetime.now().strftime("%A, %d %B %Y"), font=("Segoe UI", 11))
    date_label.pack(side=tk.RIGHT, padx=20)
    
    refresh_btn = ttk.Button(title_frame, text="🔄 Refresh", command=lambda: dashboard_page(parent))
    refresh_btn.pack(side=tk.RIGHT, padx=5)
    
    today = datetime.now().date()
    
    total_customers = fetch_query("SELECT COUNT(*) FROM customers")[0][0]
    total_items = fetch_query("SELECT COUNT(*) FROM items WHERE is_active = 1")[0][0]
    total_employees = fetch_query("SELECT COUNT(*) FROM employees WHERE status = 'Active'")[0][0]
    total_suppliers = fetch_query("SELECT COUNT(*) FROM suppliers")[0][0]
    
    today_sales = fetch_query("""
        SELECT COALESCE(SUM(total_amount), 0)
        FROM bills
        WHERE bill_type = 'Sales' AND DATE(bill_date) = ?
    """, (today,))[0][0]
    
    today_purchases = fetch_query("""
        SELECT COALESCE(SUM(total_amount), 0)
        FROM bills
        WHERE bill_type = 'Purchase' AND DATE(bill_date) = ?
    """, (today,))[0][0]
    
    total_stock_value = fetch_query("""
        SELECT COALESCE(SUM(quantity * price), 0) FROM items WHERE is_active = 1
    """)[0][0]
    
    current_rate = fetch_query("""
        SELECT rate_per_gram FROM gold_rates 
        WHERE purity = '22K' AND is_active = 1
        ORDER BY rate_date DESC LIMIT 1
    """)
    gold_rate_22k = current_rate[0][0] if current_rate else 0
    
    gold_stock = fetch_query("""
        SELECT COALESCE(SUM(i.quantity * i.price), 0), COALESCE(SUM(i.weight_in_gm * i.quantity), 0)
        FROM items i
        JOIN materials m ON i.material_id = m.id
        WHERE i.is_active = 1 AND m.name = 'Gold'
    """)
    gold_value = gold_stock[0][0] if gold_stock else 0
    gold_weight = gold_stock[0][1] if gold_stock else 0
    
    diamond_stock = fetch_query("""
        SELECT COALESCE(SUM(i.quantity * i.price), 0), COALESCE(SUM(i.diamond_carat * i.quantity), 0)
        FROM items i
        JOIN materials m ON i.material_id = m.id
        WHERE i.is_active = 1 AND m.name = 'Diamond'
    """)
    diamond_value = diamond_stock[0][0] if diamond_stock else 0
    diamond_carat = diamond_stock[0][1] if diamond_stock else 0
    
    pending_orders = fetch_query("""
        SELECT COUNT(*) FROM advance_orders WHERE status IN ('Pending', 'In Progress')
    """)[0][0]
    
    overdue_orders = fetch_query("""
        SELECT COUNT(*) FROM advance_orders 
        WHERE status IN ('Pending', 'In Progress') AND expected_delivery_date < ?
    """, (today,))[0][0]
    
    stats_frame = ttk.Frame(scrollable_frame)
    stats_frame.pack(fill=tk.X, padx=20, pady=10)
    
    stats = [
        ("Today's Sales", f"₹{today_sales:,.2f}", SUCCESS_COLOR),
        ("Today's Purchases", f"₹{today_purchases:,.2f}", WARNING_COLOR),
        ("Gold Rate (22K)", f"₹{gold_rate_22k:,.2f}/gm", GOLD_COLOR),
        ("Total Stock Value", f"₹{total_stock_value:,.2f}", PRIMARY_COLOR),
    ]
    
    for i, (title, value, color) in enumerate(stats):
        create_stat_card(stats_frame, title, value, i, color)
    
    stats_frame2 = ttk.Frame(scrollable_frame)
    stats_frame2.pack(fill=tk.X, padx=20, pady=10)
    
    stats2 = [
        ("Gold Stock", f"₹{gold_value:,.0f}\n({gold_weight:.2f} gm)", GOLD_COLOR),
        ("Diamond Stock", f"₹{diamond_value:,.0f}\n({diamond_carat:.2f} ct)", DIAMOND_COLOR),
        ("Pending Orders", f"{pending_orders}" + (f" ({overdue_orders} overdue)" if overdue_orders else ""), WARNING_COLOR if overdue_orders else INFO_COLOR),
        ("Total Customers", str(total_customers), SUCCESS_COLOR),
    ]
    
    for i, (title, value, color) in enumerate(stats2):
        create_stat_card(stats_frame2, title, value, i, color)
    
    stats_frame3 = ttk.Frame(scrollable_frame)
    stats_frame3.pack(fill=tk.X, padx=20, pady=10)
    
    stats3 = [
        ("Total Items", str(total_items), SUCCESS_COLOR),
        ("Active Employees", str(total_employees), WARNING_COLOR),
        ("Total Suppliers", str(total_suppliers), SECONDARY_COLOR),
        ("Net Today", f"₹{(today_sales - today_purchases):,.2f}", SUCCESS_COLOR if today_sales >= today_purchases else WARNING_COLOR),
    ]
    
    for i, (title, value, color) in enumerate(stats3):
        create_stat_card(stats_frame3, title, value, i, color)
    
    charts_frame = ttk.Frame(scrollable_frame)
    charts_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
    
    left_chart = ttk.LabelFrame(charts_frame, text="Sales vs Purchases (Last 7 Days)", padding=10)
    left_chart.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
    
    create_sales_chart(left_chart)
    
    right_chart = ttk.LabelFrame(charts_frame, text="Stock Distribution by Material", padding=10)
    right_chart.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
    
    create_material_pie_chart(right_chart)
    
    leaderboard_frame = ttk.Frame(scrollable_frame)
    leaderboard_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
    
    employee_leaderboard = ttk.LabelFrame(leaderboard_frame, text="🏆 Employee Sales Leaderboard", padding=10)
    employee_leaderboard.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
    
    create_employee_leaderboard(employee_leaderboard)
    
    top_items_frame = ttk.LabelFrame(leaderboard_frame, text="📊 Top Selling Items", padding=10)
    top_items_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
    
    create_top_items_table(top_items_frame)
    
    bottom_frame = ttk.Frame(scrollable_frame)
    bottom_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
    
    recent_sales_frame = ttk.LabelFrame(bottom_frame, text="Recent Sales", padding=10)
    recent_sales_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
    
    create_recent_sales_table(recent_sales_frame)
    
    pending_orders_frame = ttk.LabelFrame(bottom_frame, text="Pending Advance Orders", padding=10)
    pending_orders_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
    
    create_pending_orders_table(pending_orders_frame)

def create_stat_card(parent, title, value, column, color):
    card = tk.Frame(parent, bg="white", relief=tk.RAISED, bd=1)
    card.grid(row=0, column=column, padx=10, pady=5, sticky='nsew')
    parent.columnconfigure(column, weight=1)
    
    color_bar = tk.Frame(card, bg=color, height=4)
    color_bar.pack(fill=tk.X)
    
    content = tk.Frame(card, bg="white", padx=15, pady=10)
    content.pack(fill=tk.BOTH, expand=True)
    
    title_lbl = tk.Label(content, text=title, font=("Segoe UI", 10), bg="white", fg="#666")
    title_lbl.pack(anchor="w")
    
    value_lbl = tk.Label(content, text=value, font=("Segoe UI", 16, "bold"), bg="white", fg="#333")
    value_lbl.pack(anchor="w")

def create_sales_chart(parent):
    dates = []
    sales_data = []
    purchase_data = []
    
    for i in range(6, -1, -1):
        date = datetime.now().date() - timedelta(days=i)
        dates.append(date.strftime("%d/%m"))
        
        sale = fetch_query("""
            SELECT COALESCE(SUM(total_amount), 0)
            FROM bills WHERE bill_type = 'Sales' AND DATE(bill_date) = ?
        """, (date,))[0][0]
        sales_data.append(float(sale))
        
        purchase = fetch_query("""
            SELECT COALESCE(SUM(total_amount), 0)
            FROM bills WHERE bill_type = 'Purchase' AND DATE(bill_date) = ?
        """, (date,))[0][0]
        purchase_data.append(float(purchase))
    
    fig = Figure(figsize=(5, 3), dpi=100)
    ax = fig.add_subplot(111)
    
    x = range(len(dates))
    width = 0.35
    
    ax.bar([i - width/2 for i in x], sales_data, width, label='Sales', color=SUCCESS_COLOR)
    ax.bar([i + width/2 for i in x], purchase_data, width, label='Purchases', color=WARNING_COLOR)
    
    ax.set_ylabel('Amount (₹)')
    ax.set_xticks(x)
    ax.set_xticklabels(dates, rotation=45)
    ax.legend()
    ax.set_facecolor('#f8f9fa')
    fig.patch.set_facecolor('#f8f9fa')
    fig.tight_layout()
    
    canvas = FigureCanvasTkAgg(fig, master=parent)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

def create_material_pie_chart(parent):
    material_data = fetch_query("""
        SELECT COALESCE(m.name, 'Other') as material, 
               COALESCE(SUM(i.quantity * i.price), 0) as value
        FROM items i
        LEFT JOIN materials m ON i.material_id = m.id
        WHERE i.is_active = 1
        GROUP BY m.name
        ORDER BY value DESC
    """)
    
    if not material_data or all(row[1] == 0 for row in material_data):
        no_data_label = ttk.Label(parent, text="No stock data available", font=("Segoe UI", 12))
        no_data_label.pack(expand=True)
        return
    
    labels = [row[0] for row in material_data if row[1] > 0]
    sizes = [float(row[1]) for row in material_data if row[1] > 0]
    colors = [GOLD_COLOR, DIAMOND_COLOR, '#C0C0C0', '#E5E4E2', '#9966FF', '#FF9F40']
    
    if not labels:
        no_data_label = ttk.Label(parent, text="No stock data available", font=("Segoe UI", 12))
        no_data_label.pack(expand=True)
        return
    
    fig = Figure(figsize=(4, 3), dpi=100)
    ax = fig.add_subplot(111)
    
    ax.pie(sizes, labels=labels, colors=colors[:len(sizes)], 
           autopct='%1.1f%%', startangle=90)
    ax.axis('equal')
    fig.patch.set_facecolor('#f8f9fa')
    fig.tight_layout()
    
    canvas = FigureCanvasTkAgg(fig, master=parent)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

def create_employee_leaderboard(parent):
    today = datetime.now().date()
    first_day_of_month = today.replace(day=1)
    
    employee_sales = fetch_query("""
        SELECT e.name, 
               COUNT(b.id) as bill_count,
               COALESCE(SUM(b.total_amount), 0) as total_sales,
               COALESCE(SUM(CASE WHEN DATE(b.bill_date) = ? THEN b.total_amount ELSE 0 END), 0) as today_sales
        FROM employees e
        LEFT JOIN bills b ON e.id = b.employee_id AND b.bill_type = 'Sales' AND b.status != 'Cancelled'
                           AND DATE(b.bill_date) >= ?
        WHERE e.status = 'Active'
        GROUP BY e.id, e.name
        ORDER BY total_sales DESC
        LIMIT 10
    """, (today, first_day_of_month))
    
    columns = ('Rank', 'Employee', 'Bills', 'Today', 'Month Total')
    tree = ttk.Treeview(parent, columns=columns, height=6, show='headings')
    
    tree.column('Rank', width=50, anchor='center')
    tree.column('Employee', width=120, anchor='w')
    tree.column('Bills', width=50, anchor='center')
    tree.column('Today', width=90, anchor='e')
    tree.column('Month Total', width=100, anchor='e')
    
    for col in columns:
        tree.heading(col, text=col)
    
    medals = ['🥇', '🥈', '🥉']
    
    for idx, emp in enumerate(employee_sales):
        rank = medals[idx] if idx < 3 else str(idx + 1)
        tree.insert('', 'end', values=(
            rank,
            emp[0],
            emp[1],
            f"₹{emp[3]:,.0f}",
            f"₹{emp[2]:,.0f}"
        ))
    
    if not employee_sales:
        tree.insert('', 'end', values=('', 'No sales data', '', '', ''))
    
    tree.pack(fill=tk.BOTH, expand=True)

def create_top_items_table(parent):
    top_items = fetch_query("""
        SELECT i.name, COALESCE(m.name, 'N/A') as material,
               COALESCE(SUM(bi.quantity), 0) as qty_sold,
               COALESCE(SUM(bi.line_total), 0) as revenue
        FROM bill_items bi
        JOIN items i ON bi.item_id = i.id
        LEFT JOIN materials m ON i.material_id = m.id
        JOIN bills b ON bi.bill_id = b.id
        WHERE b.bill_type = 'Sales' AND b.status != 'Cancelled'
              AND DATE(b.bill_date) >= DATE('now', '-30 days')
        GROUP BY i.id, i.name, m.name
        ORDER BY revenue DESC
        LIMIT 8
    """)
    
    columns = ('Item', 'Material', 'Qty', 'Revenue')
    tree = ttk.Treeview(parent, columns=columns, height=6, show='headings')
    
    tree.column('Item', width=140, anchor='w')
    tree.column('Material', width=70, anchor='center')
    tree.column('Qty', width=50, anchor='center')
    tree.column('Revenue', width=90, anchor='e')
    
    for col in columns:
        tree.heading(col, text=col)
    
    for item in top_items:
        tree.insert('', 'end', values=(
            item[0][:20] + '...' if len(item[0]) > 20 else item[0],
            item[1],
            int(item[2]),
            f"₹{item[3]:,.0f}"
        ))
    
    if not top_items:
        tree.insert('', 'end', values=('No sales data', '', '', ''))
    
    tree.pack(fill=tk.BOTH, expand=True)

def create_recent_sales_table(parent):
    columns = ('Bill #', 'Customer', 'Amount', 'Date')
    tree = ttk.Treeview(parent, columns=columns, height=6, show='headings')
    
    for col in columns:
        tree.heading(col, text=col)
        tree.column(col, width=100)
    
    recent_sales = fetch_query("""
        SELECT b.bill_number, COALESCE(c.name, 'Walk-in'), b.total_amount, b.bill_date
        FROM bills b
        LEFT JOIN customers c ON b.customer_id = c.id
        WHERE b.bill_type = 'Sales' AND b.status != 'Cancelled'
        ORDER BY b.date_created DESC
        LIMIT 5
    """)
    
    for sale in recent_sales:
        tree.insert('', 'end', values=(sale[0], sale[1], f"₹{sale[2]:,.2f}", sale[3]))
    
    tree.pack(fill=tk.BOTH, expand=True)

def create_pending_orders_table(parent):
    columns = ('Order #', 'Customer', 'Material', 'Delivery')
    tree = ttk.Treeview(parent, columns=columns, height=6, show='headings')
    
    for col in columns:
        tree.heading(col, text=col)
        tree.column(col, width=100)
    
    pending_orders = fetch_query("""
        SELECT ao.order_number, c.name, ao.material_type, ao.expected_delivery_date
        FROM advance_orders ao
        JOIN customers c ON ao.customer_id = c.id
        WHERE ao.status IN ('Pending', 'In Progress')
        ORDER BY ao.expected_delivery_date ASC
        LIMIT 5
    """)
    
    today = datetime.now().date()
    for order in pending_orders:
        is_overdue = order[3] and str(order[3]) < str(today)
        delivery_text = str(order[3]) + (' ⚠️' if is_overdue else '') if order[3] else 'N/A'
        tree.insert('', 'end', values=(order[0], order[1], order[2], delivery_text))
    
    tree.pack(fill=tk.BOTH, expand=True)
