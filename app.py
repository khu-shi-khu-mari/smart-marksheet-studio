import os, sys, sqlite3, shutil, subprocess, webbrowser
from pathlib import Path
from datetime import date, datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

APP_NAME = "SMART MARKSHEET STUDIO"

def data_dir():
    root = Path(os.getenv("APPDATA", Path.home())) / "SmartMarksheetStudio"
    root.mkdir(parents=True, exist_ok=True)
    (root / "PDFs").mkdir(exist_ok=True)
    return root

DATA = data_dir()
DB = DATA / "smart_marksheet.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS students(
 id INTEGER PRIMARY KEY AUTOINCREMENT, reg_no TEXT UNIQUE NOT NULL, enrollment_no TEXT,
 name TEXT NOT NULL, father TEXT, mother TEXT, dob TEXT, gender TEXT, mobile TEXT,
 alt_mobile TEXT, email TEXT, address TEXT, village TEXT, post_office TEXT, district TEXT,
 state TEXT, pin TEXT, aadhaar TEXT, photo TEXT, admission_date TEXT, session TEXT,
 category TEXT, course TEXT, class_name TEXT, batch TEXT, center TEXT, roll_no TEXT, status TEXT
);
CREATE TABLE IF NOT EXISTS centers(
 id INTEGER PRIMARY KEY AUTOINCREMENT, center_name TEXT NOT NULL, center_code TEXT UNIQUE,
 head_name TEXT, phone TEXT, email TEXT, address TEXT, district TEXT, state TEXT, pin TEXT,
 affiliation_no TEXT, registration_no TEXT, status TEXT
);
CREATE TABLE IF NOT EXISTS courses(
 id INTEGER PRIMARY KEY AUTOINCREMENT, course_name TEXT NOT NULL, course_code TEXT UNIQUE,
 duration TEXT, course_type TEXT, fees REAL DEFAULT 0, eligibility TEXT, description TEXT
);
CREATE TABLE IF NOT EXISTS subjects(
 id INTEGER PRIMARY KEY AUTOINCREMENT, course TEXT, subject_name TEXT NOT NULL,
 subject_code TEXT, max_marks REAL DEFAULT 100, pass_marks REAL DEFAULT 33,
 theory_max REAL DEFAULT 100, practical_max REAL DEFAULT 0, internal_max REAL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS payments(
 id INTEGER PRIMARY KEY AUTOINCREMENT, receipt_no TEXT UNIQUE, reg_no TEXT, student_name TEXT,
 center TEXT, course TEXT, total_fees REAL DEFAULT 0, amount REAL NOT NULL,
 payment_date TEXT, mode TEXT, transaction_id TEXT, remarks TEXT
);
CREATE TABLE IF NOT EXISTS exams(
 id INTEGER PRIMARY KEY AUTOINCREMENT, exam_name TEXT NOT NULL, exam_code TEXT,
 exam_type TEXT, session TEXT, course TEXT, exam_date TEXT
);
CREATE TABLE IF NOT EXISTS marks(
 id INTEGER PRIMARY KEY AUTOINCREMENT, exam_id INTEGER, reg_no TEXT, student_name TEXT,
 roll_no TEXT, course TEXT, subject TEXT, max_marks REAL, pass_marks REAL,
 theory REAL DEFAULT 0, practical REAL DEFAULT 0, internal REAL DEFAULT 0,
 obtained REAL DEFAULT 0, UNIQUE(exam_id, reg_no, subject)
);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS custom_fields(
 id INTEGER PRIMARY KEY AUTOINCREMENT, module TEXT, field_name TEXT, field_type TEXT,
 required INTEGER DEFAULT 0, options TEXT
);
"""

class Store:
    def __init__(self):
        self.conn = sqlite3.connect(DB)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.executescript(SCHEMA)
        self.conn.commit()
    def all(self, sql, args=()): return self.conn.execute(sql, args).fetchall()
    def one(self, sql, args=()): return self.conn.execute(sql, args).fetchone()
    def run(self, sql, args=()):
        cur = self.conn.execute(sql, args); self.conn.commit(); return cur.lastrowid
    def close(self): self.conn.close()

FIELDS = {
 "Students": [
  ("reg_no","Registration Number","text"),("enrollment_no","Enrollment Number","text"),
  ("name","Student Name","text"),("father","Father's Name","text"),("mother","Mother's Name","text"),
  ("dob","Date of Birth (YYYY-MM-DD)","text"),("gender","Gender","choice:Male|Female|Other"),
  ("mobile","Mobile Number","text"),("alt_mobile","Alternate Mobile","text"),("email","Email","text"),
  ("address","Complete Address","long"),("village","Village","text"),("post_office","Post Office","text"),
  ("district","District","text"),("state","State","text"),("pin","PIN Code","text"),
  ("aadhaar","Aadhaar (optional)","text"),("photo","Photo Path (optional)","file"),
  ("admission_date","Admission Date","text"),("session","Academic Session","text"),
  ("category","Category","text"),("course","Course","text"),("class_name","Class","text"),
  ("batch","Batch","text"),("center","Center","text"),("roll_no","Roll Number","text"),
  ("status","Status","choice:Active|Completed|Inactive")],
 "Centers": [("center_name","Center Name","text"),("center_code","Center Code","text"),
  ("head_name","Center Head","text"),("phone","Contact Number","text"),("email","Email","text"),
  ("address","Address","long"),("district","District","text"),("state","State","text"),
  ("pin","PIN Code","text"),("affiliation_no","Affiliation Number","text"),
  ("registration_no","Registration Number","text"),("status","Status","choice:Active|Inactive")],
 "Courses": [("course_name","Course Name","text"),("course_code","Course Code","text"),
  ("duration","Duration","text"),("course_type","Course Type","text"),("fees","Course Fees","number"),
  ("eligibility","Eligibility","text"),("description","Description","long")],
 "Subjects": [("course","Course","text"),("subject_name","Subject Name","text"),
  ("subject_code","Subject Code","text"),("max_marks","Maximum Marks","number"),
  ("pass_marks","Passing Marks","number"),("theory_max","Theory Maximum","number"),
  ("practical_max","Practical Maximum","number"),("internal_max","Internal Maximum","number")],
 "Examinations": [("exam_name","Examination Name","text"),("exam_code","Exam Code","text"),
  ("exam_type","Exam Type","text"),("session","Academic Session","text"),("course","Course","text"),
  ("exam_date","Exam Date","text")],
}

TABLES = {"Students":"students","Centers":"centers","Courses":"courses","Subjects":"subjects","Examinations":"exams"}
DISPLAY = {
 "Students":["reg_no","name","father","mobile","course","center","session","status"],
 "Centers":["center_name","center_code","head_name","phone","district","status"],
 "Courses":["course_name","course_code","duration","fees","course_type"],
 "Subjects":["course","subject_name","subject_code","max_marks","pass_marks"],
 "Examinations":["exam_name","exam_code","session","course","exam_date"]
}
LABELS = {k:v for group in FIELDS.values() for k,v,_ in group}

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME); self.geometry("1320x800"); self.minsize(1050,650)
        self.store = Store(); self.current = None
        self.configure(bg="#eef2f7")
        self.style = ttk.Style(self); self.style.theme_use("clam")
        self.style.configure("Treeview", rowheight=27, font=("Segoe UI",9))
        self.style.configure("Treeview.Heading", font=("Segoe UI",9,"bold"))
        self.style.configure("TButton", font=("Segoe UI",9), padding=6)
        self.build_shell(); self.show_dashboard()
        self.protocol("WM_DELETE_WINDOW", self.close_app)

    def build_shell(self):
        self.sidebar=tk.Frame(self,bg="#172b4d",width=235); self.sidebar.pack(side="left",fill="y"); self.sidebar.pack_propagate(False)
        tk.Label(self.sidebar,text="🎓  SMART MARKSHEET",bg="#172b4d",fg="white",font=("Segoe UI",14,"bold")).pack(pady=(22,2))
        tk.Label(self.sidebar,text="STUDIO",bg="#172b4d",fg="#8fb9ef",font=("Segoe UI",10,"bold")).pack(pady=(0,22))
        self.main=tk.Frame(self,bg="#eef2f7"); self.main.pack(side="right",fill="both",expand=True)
        nav=[("Dashboard",self.show_dashboard),("Students",lambda:self.show_crud("Students")),
             ("Centers",lambda:self.show_crud("Centers")),("Courses",lambda:self.show_crud("Courses")),
             ("Subjects",lambda:self.show_crud("Subjects")),("Fees Management",self.show_fees),
             ("Examinations",lambda:self.show_crud("Examinations")),("Marks Entry",self.show_marks),
             ("Marksheet Generator",self.make_marksheet),("Certificate Generator",self.make_certificate),
             ("Custom Fields",self.custom_fields),("Reports",self.reports),("Institution Settings",self.settings),
             ("Backup & Restore",self.backup)]
        for name,cmd in nav:
            b=tk.Button(self.sidebar,text="  "+name,command=cmd,anchor="w",bg="#203a60",fg="white",
                        activebackground="#315783",activeforeground="white",relief="flat",
                        font=("Segoe UI",10),padx=12,pady=9,cursor="hand2")
            b.pack(fill="x",padx=10,pady=2)
        tk.Label(self.sidebar,text="Offline desktop edition",bg="#172b4d",fg="#aabbd0",
                 font=("Segoe UI",8)).pack(side="bottom",pady=15)

    def clear(self):
        for w in self.main.winfo_children(): w.destroy()
    def header(self,title,subtitle=""):
        top=tk.Frame(self.main,bg="#eef2f7"); top.pack(fill="x",padx=25,pady=(20,12))
        tk.Label(top,text=title,bg="#eef2f7",fg="#172b4d",font=("Segoe UI",21,"bold")).pack(anchor="w")
        if subtitle: tk.Label(top,text=subtitle,bg="#eef2f7",fg="#65758b",font=("Segoe UI",9)).pack(anchor="w",pady=3)
    def card(self,parent,title,value):
        f=tk.Frame(parent,bg="white",highlightbackground="#dbe3ed",highlightthickness=1)
        tk.Label(f,text=title,bg="white",fg="#65758b",font=("Segoe UI",9)).pack(anchor="w",padx=15,pady=(13,3))
        tk.Label(f,text=str(value),bg="white",fg="#1769aa",font=("Segoe UI",22,"bold")).pack(anchor="w",padx=15,pady=(0,13))
        return f
    def show_dashboard(self):
        self.clear(); self.header("Dashboard","Your institution overview — live figures from your local database")
        stats=[
         ("Total Students",self.store.one("SELECT COUNT(*) n FROM students")["n"]),
         ("Centers",self.store.one("SELECT COUNT(*) n FROM centers")["n"]),
         ("Courses",self.store.one("SELECT COUNT(*) n FROM courses")["n"]),
         ("Examinations",self.store.one("SELECT COUNT(*) n FROM exams")["n"]),
         ("Marksheet Records",self.store.one("SELECT COUNT(*) n FROM marks")["n"]),
         ("Fees Collected",f"₹{self.store.one('SELECT COALESCE(SUM(amount),0) n FROM payments')['n']:,.2f}")]
        grid=tk.Frame(self.main,bg="#eef2f7"); grid.pack(fill="x",padx=25)
        for i,(t,v) in enumerate(stats):
            c=self.card(grid,t,v); c.grid(row=i//3,column=i%3,sticky="nsew",padx=6,pady=6)
        for i in range(3): grid.grid_columnconfigure(i,weight=1)
        tk.Label(self.main,text="Quick actions",bg="#eef2f7",fg="#172b4d",font=("Segoe UI",14,"bold")).pack(anchor="w",padx=31,pady=(24,8))
        q=tk.Frame(self.main,bg="#eef2f7"); q.pack(anchor="w",padx=25)
        for text,cmd in [("＋ Add Student",lambda:self.edit_record("Students")),("＋ Add Center",lambda:self.edit_record("Centers")),
                         ("＋ Record Fee",self.show_fees),("✎ Enter Marks",self.show_marks)]:
            ttk.Button(q,text=text,command=cmd).pack(side="left",padx=6)
        recent=self.store.all("SELECT reg_no,name,course,center FROM students ORDER BY id DESC LIMIT 8")
        tk.Label(self.main,text="Recently added students",bg="#eef2f7",fg="#172b4d",font=("Segoe UI",13,"bold")).pack(anchor="w",padx=31,pady=(25,8))
        self.make_tree(self.main,["reg_no","name","course","center"],recent)

    def make_tree(self,parent,cols,rows):
        wrap=tk.Frame(parent,bg="white"); wrap.pack(fill="both",expand=True,padx=25,pady=8)
        tree=ttk.Treeview(wrap,columns=cols,show="headings")
        for c in cols: tree.heading(c,text=LABELS.get(c,c.replace("_"," ").title())); tree.column(c,width=140)
        for r in rows: tree.insert("", "end",values=[r[c] if c in r.keys() else "" for c in cols])
        sy=ttk.Scrollbar(wrap,orient="vertical",command=tree.yview); tree.configure(yscrollcommand=sy.set)
        tree.pack(side="left",fill="both",expand=True); sy.pack(side="right",fill="y")
        return tree

    def show_crud(self,module):
        self.current=module; self.clear(); self.header(module+" Management","Add, edit, search and maintain records")
        bar=tk.Frame(self.main,bg="#eef2f7"); bar.pack(fill="x",padx=25)
        search=tk.StringVar()
        ttk.Entry(bar,textvariable=search,width=35).pack(side="left",padx=(0,8))
        tree_holder=tk.Frame(self.main,bg="#eef2f7"); tree_holder.pack(fill="both",expand=True)
        tree=self.make_tree(tree_holder,DISPLAY[module],self.store.all(f"SELECT * FROM {TABLES[module]} ORDER BY id DESC"))
        def refresh():
            for x in tree.get_children(): tree.delete(x)
            q=search.get().strip()
            rows=self.store.all(f"SELECT * FROM {TABLES[module]} WHERE "+" OR ".join(f"CAST({c} AS TEXT) LIKE ?" for c in DISPLAY[module])+" ORDER BY id DESC",
                                tuple([f"%{q}%"]*len(DISPLAY[module]))) if q else self.store.all(f"SELECT * FROM {TABLES[module]} ORDER BY id DESC")
            for r in rows: tree.insert("","end",values=[r[c] for c in DISPLAY[module]])
        def selected():
            sel=tree.selection()
            if not sel: return None
            vals=tree.item(sel[0],"values")
            key=DISPLAY[module][0]
            return self.store.one(f"SELECT * FROM {TABLES[module]} WHERE {key}=?",(vals[0],))
        def edit():
            r=selected()
            if r: self.edit_record(module,r)
            else: messagebox.showinfo("Select record","Please select a row first.")
        def delete():
            r=selected()
            if not r: messagebox.showinfo("Select record","Please select a row first."); return
            if messagebox.askyesno("Confirm","Delete selected record?"):
                self.store.run(f"DELETE FROM {TABLES[module]} WHERE id=?",(r["id"],)); refresh()
        ttk.Button(bar,text="Search",command=refresh).pack(side="left")
        ttk.Button(bar,text="＋ Add New",command=lambda:self.edit_record(module)).pack(side="right",padx=4)
        ttk.Button(bar,text="Edit Selected",command=edit).pack(side="right",padx=4)
        ttk.Button(bar,text="Delete Selected",command=delete).pack(side="right",padx=4)
        ttk.Button(bar,text="Export Excel",command=lambda:self.export_excel(module)).pack(side="right",padx=4)
        tree.bind("<Double-1>",lambda e:edit())

    def edit_record(self,module,record=None):
        fields=FIELDS[module]; win=tk.Toplevel(self); win.title(("Edit " if record else "Add ")+module[:-1] if module.endswith("s") else module)
        win.geometry("760x680"); win.transient(self); win.grab_set()
        canvas=tk.Canvas(win,bg="white",highlightthickness=0); sb=ttk.Scrollbar(win,orient="vertical",command=canvas.yview)
        inner=tk.Frame(canvas,bg="white"); canvas.create_window((0,0),window=inner,anchor="nw"); canvas.configure(yscrollcommand=sb.set)
        inner.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.pack(side="left",fill="both",expand=True); sb.pack(side="right",fill="y")
        tk.Label(inner,text=("Edit " if record else "Add ")+module,bg="white",fg="#172b4d",font=("Segoe UI",16,"bold")).grid(row=0,column=0,columnspan=2,padx=20,pady=15,sticky="w")
        vars={}
        for i,(key,label,typ) in enumerate(fields,1):
            tk.Label(inner,text=label,bg="white",font=("Segoe UI",9)).grid(row=i,column=0,sticky="w",padx=20,pady=5)
            if typ.startswith("choice:"):
                var=tk.StringVar(value=(record[key] if record else typ.split(":",1)[1].split("|")[0]))
                w=ttk.Combobox(inner,textvariable=var,values=typ.split(":",1)[1].split("|"),state="readonly",width=43)
            elif typ=="long":
                var=tk.StringVar(value=(record[key] or "") if record else ""); w=tk.Entry(inner,textvariable=var,width=46)
            elif typ=="file":
                var=tk.StringVar(value=(record[key] or "") if record else "")
                row=tk.Frame(inner,bg="white"); w=tk.Entry(row,textvariable=var,width=34); w.pack(side="left")
                ttk.Button(row,text="Browse",command=lambda v=var:self.pick_file(v)).pack(side="left",padx=4); w=row
            else:
                var=tk.StringVar(value=(str(record[key]) if record and record[key] is not None else ""))
                w=tk.Entry(inner,textvariable=var,width=46)
            w.grid(row=i,column=1,sticky="w",padx=20,pady=5); vars[key]=var
        def save():
            data={k:v.get().strip() for k,v in vars.items()}
            if module=="Students" and (not data.get("reg_no") or not data.get("name")):
                messagebox.showerror("Required","Registration Number and Student Name are required.",parent=win); return
            if module=="Centers" and not data.get("center_name"):
                messagebox.showerror("Required","Center Name is required.",parent=win); return
            if module=="Courses" and not data.get("course_name"):
                messagebox.showerror("Required","Course Name is required.",parent=win); return
            if module=="Subjects" and not data.get("subject_name"):
                messagebox.showerror("Required","Subject Name is required.",parent=win); return
            if module=="Examinations" and not data.get("exam_name"):
                messagebox.showerror("Required","Examination Name is required.",parent=win); return
            for k in ("fees","max_marks","pass_marks","theory_max","practical_max","internal_max"):
                if k in data: data[k]=float(data[k] or 0)
            try:
                if record:
                    self.store.run(f"UPDATE {TABLES[module]} SET "+",".join(f"{k}=?" for k in data)+" WHERE id=?",tuple(data.values())+(record["id"],))
                else:
                    self.store.run(f"INSERT INTO {TABLES[module]} ({','.join(data)}) VALUES ({','.join('?' for _ in data)})",tuple(data.values()))
                win.destroy()
                if self.current==module: self.show_crud(module)
                else: self.show_dashboard()
            except sqlite3.IntegrityError as e: messagebox.showerror("Duplicate / Database error",str(e),parent=win)
            except ValueError: messagebox.showerror("Invalid number","Please enter valid numeric values.",parent=win)
            except Exception as e: messagebox.showerror("Error",str(e),parent=win)
        ttk.Button(inner,text="Save Record",command=save).grid(row=len(fields)+1,column=1,sticky="e",padx=20,pady=20)

    def pick_file(self,var):
        p=filedialog.askopenfilename(filetypes=[("Images","*.png *.jpg *.jpeg *.bmp"),("All files","*.*")])
        if p: var.set(p)

    def show_fees(self):
        self.clear(); self.header("Fees Management","Record payments and generate receipt PDFs")
        form=tk.Frame(self.main,bg="white"); form.pack(fill="x",padx=25,pady=8)
        fields=[("reg_no","Registration No."),("amount","Payment Amount"),("payment_date","Payment Date"),("mode","Payment Mode"),("transaction_id","Transaction ID"),("remarks","Remarks")]
        v={}
        for i,(k,l) in enumerate(fields):
            r=i//3;c=i%3
            tk.Label(form,text=l,bg="white").grid(row=r*2,column=c,sticky="w",padx=12,pady=(10,2))
            v[k]=tk.StringVar(value=date.today().isoformat() if k=="payment_date" else "")
            ttk.Entry(form,textvariable=v[k],width=27).grid(row=r*2+1,column=c,padx=12,pady=(0,8),sticky="w")
        def save():
            s=self.store.one("SELECT * FROM students WHERE reg_no=?",(v["reg_no"].get().strip(),))
            if not s: messagebox.showerror("Student not found","Enter an existing student registration number."); return
            try: amt=float(v["amount"].get())
            except: messagebox.showerror("Invalid amount","Enter a valid payment amount."); return
            total=float(self.store.one("SELECT COALESCE(fees,0) f FROM courses WHERE course_name=?",(s["course"],))["f"] or 0) if s["course"] else 0
            receipt="FEE-"+datetime.now().strftime("%Y%m%d%H%M%S")
            self.store.run("""INSERT INTO payments(receipt_no,reg_no,student_name,center,course,total_fees,amount,payment_date,mode,transaction_id,remarks)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)""",(receipt,s["reg_no"],s["name"],s["center"],s["course"],total,amt,v["payment_date"].get(),v["mode"].get(),v["transaction_id"].get(),v["remarks"].get()))
            self.fee_pdf(receipt); messagebox.showinfo("Saved",f"Payment saved. Receipt: {receipt}")
            self.show_fees()
        ttk.Button(form,text="Save Payment + PDF Receipt",command=save).grid(row=4,column=2,padx=12,pady=10,sticky="e")
        rows=self.store.all("SELECT receipt_no,reg_no,student_name,amount,payment_date,mode FROM payments ORDER BY id DESC")
        self.make_tree(self.main,["receipt_no","reg_no","student_name","amount","payment_date","mode"],rows)

    def fee_pdf(self,receipt):
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas
            r=self.store.one("SELECT * FROM payments WHERE receipt_no=?",(receipt,))
            path=DATA/"PDFs"/f"{receipt}.pdf"; c=canvas.Canvas(str(path),pagesize=A4); w,h=A4
            c.setStrokeColorRGB(.1,.3,.55); c.setLineWidth(2); c.rect(35,35,w-70,h-70)
            c.setFont("Helvetica-Bold",20); c.drawCentredString(w/2,h-90,"FEE PAYMENT RECEIPT")
            c.setFont("Helvetica",11)
            y=h-150
            for label,key in [("Receipt No","receipt_no"),("Student","student_name"),("Registration No","reg_no"),("Center","center"),("Course","course"),("Total Course Fees","total_fees"),("Amount Paid","amount"),("Payment Date","payment_date"),("Payment Mode","mode"),("Transaction ID","transaction_id"),("Remarks","remarks")]:
                c.drawString(75,y,f"{label}: {r[key] or ''}"); y-=30
            c.save(); return path
        except ImportError: messagebox.showerror("Missing library","Install reportlab using requirements.txt."); return None

    def show_marks(self):
        self.clear(); self.header("Marks Entry","Choose an examination and enter subject-wise marks")
        box=tk.Frame(self.main,bg="white"); box.pack(fill="x",padx=25,pady=8)
        exams=self.store.all("SELECT id,exam_name FROM exams ORDER BY id DESC")
        ev=tk.StringVar(value=(f"{exams[0]['id']} - {exams[0]['exam_name']}" if exams else ""))
        ttk.Label(box,text="Examination").pack(side="left",padx=10,pady=15)
        ttk.Combobox(box,textvariable=ev,values=[f"{x['id']} - {x['exam_name']}" for x in exams],width=35,state="readonly").pack(side="left",padx=5)
        v={}
        for k,l in [("reg_no","Registration No."),("subject","Subject"),("max_marks","Max Marks"),("pass_marks","Pass Marks"),("theory","Theory"),("practical","Practical"),("internal","Internal")]:
            ttk.Label(box,text=l).pack(side="left",padx=(8,2))
            v[k]=tk.StringVar(); ttk.Entry(box,textvariable=v[k],width=10).pack(side="left")
        def save():
            try:
                if not ev.get(): raise ValueError("Create an examination first.")
                eid=int(ev.get().split(" - ")[0]); s=self.store.one("SELECT * FROM students WHERE reg_no=?",(v["reg_no"].get().strip(),))
                if not s: raise ValueError("Student registration number not found.")
                maxm=float(v["max_marks"].get()); pm=float(v["pass_marks"].get()); th=float(v["theory"].get() or 0); pr=float(v["practical"].get() or 0); it=float(v["internal"].get() or 0)
                obt=th+pr+it
                if obt>maxm: raise ValueError("Obtained marks cannot exceed maximum marks.")
                self.store.run("""INSERT INTO marks(exam_id,reg_no,student_name,roll_no,course,subject,max_marks,pass_marks,theory,practical,internal,obtained)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(exam_id,reg_no,subject) DO UPDATE SET
                max_marks=excluded.max_marks,pass_marks=excluded.pass_marks,theory=excluded.theory,
                practical=excluded.practical,internal=excluded.internal,obtained=excluded.obtained""",
                (eid,s["reg_no"],s["name"],s["roll_no"],s["course"],v["subject"].get(),maxm,pm,th,pr,it,obt))
                messagebox.showinfo("Saved","Marks saved successfully."); self.show_marks()
            except Exception as e: messagebox.showerror("Cannot save",str(e))
        ttk.Button(box,text="Save Marks",command=save).pack(side="left",padx=10)
        rows=self.store.all("SELECT exam_id,reg_no,student_name,subject,max_marks,obtained FROM marks ORDER BY id DESC")
        self.make_tree(self.main,["exam_id","reg_no","student_name","subject","max_marks","obtained"],rows)

    def make_marksheet(self):
        self.document_form("Marksheet Generator",False)
    def make_certificate(self):
        self.document_form("Certificate Generator",True)
    def document_form(self,title,certificate):
        self.clear(); self.header(title,"Generate a printable PDF using saved student records")
        f=tk.Frame(self.main,bg="white"); f.pack(fill="x",padx=25,pady=10)
        vals={}
        for i,(k,l) in enumerate([("reg_no","Student Registration No."),("institution","Institution Name"),("issue_date","Issue Date")]):
            tk.Label(f,text=l,bg="white").grid(row=i,column=0,sticky="w",padx=15,pady=7)
            vals[k]=tk.StringVar(value=date.today().isoformat() if k=="issue_date" else "")
            ttk.Entry(f,textvariable=vals[k],width=45).grid(row=i,column=1,padx=15,pady=7)
        if certificate:
            tk.Label(f,text="Certificate Type",bg="white").grid(row=3,column=0,sticky="w",padx=15,pady=7)
            vals["type"]=tk.StringVar(value="Course Completion Certificate")
            ttk.Combobox(f,textvariable=vals["type"],values=["Course Completion Certificate","Diploma Certificate","Training Certificate","Participation Certificate","Achievement Certificate","Experience Certificate","Custom Certificate"],width=42).grid(row=3,column=1,padx=15,pady=7)
        def generate():
            s=self.store.one("SELECT * FROM students WHERE reg_no=?",(vals["reg_no"].get().strip(),))
            if not s: messagebox.showerror("Student not found","Enter a valid registration number."); return
            try:
                from reportlab.lib.pagesizes import A4, landscape
                from reportlab.pdfgen import canvas
                from reportlab.lib.colors import HexColor
                if certificate:
                    docno="CERT-"+datetime.now().strftime("%Y%m%d%H%M%S"); path=DATA/"PDFs"/f"{docno}.pdf"; size=landscape(A4)
                else:
                    docno="MRK-"+datetime.now().strftime("%Y%m%d%H%M%S"); path=DATA/"PDFs"/f"{docno}.pdf"; size=A4
                c=canvas.Canvas(str(path),pagesize=size); w,h=size
                c.setStrokeColor(HexColor("#244d78")); c.setLineWidth(4); c.rect(28,28,w-56,h-56)
                c.setStrokeColor(HexColor("#b68b35")); c.setLineWidth(1); c.rect(38,38,w-76,h-76)
                c.setFillColor(HexColor("#17395e")); c.setFont("Helvetica-Bold",23 if certificate else 19)
                c.drawCentredString(w/2,h-100,vals["institution"].get() or "INSTITUTION NAME")
                if certificate:
                    c.setFont("Helvetica-Bold",26); c.drawCentredString(w/2,h-180,vals["type"].get().upper())
                    c.setFont("Helvetica",15); c.drawCentredString(w/2,h-245,"This is to certify that")
                    c.setFont("Helvetica-Bold",23); c.drawCentredString(w/2,h-290,s["name"])
                    c.setFont("Helvetica",14); c.drawCentredString(w/2,h-335,f"Father's Name: {s['father'] or ''}")
                    c.drawCentredString(w/2,h-370,f"has completed the course: {s['course'] or ''}")
                    c.drawCentredString(w/2,h-405,f"Registration No: {s['reg_no']}     Session: {s['session'] or ''}")
                    c.setFont("Helvetica",11); c.drawString(85,90,f"Issue Date: {vals['issue_date'].get()}"); c.drawRightString(w-85,90,"Authorized Signature")
                else:
                    c.setFont("Helvetica-Bold",20); c.drawCentredString(w/2,h-145,"STATEMENT OF MARKS")
                    c.setFont("Helvetica",10)
                    y=h-190
                    for label,value in [("Student Name",s["name"]),("Father's Name",s["father"]),("Registration No",s["reg_no"]),("Roll Number",s["roll_no"]),("Course",s["course"]),("Center",s["center"]),("Session",s["session"]),("Date of Birth",s["dob"])]:
                        c.drawString(65,y,f"{label}: {value or ''}"); y-=22
                    marks=self.store.all("SELECT subject,max_marks,obtained,pass_marks FROM marks WHERE reg_no=? ORDER BY subject",(s["reg_no"],))
                    y-=12; c.setFont("Helvetica-Bold",10)
                    c.drawString(65,y,"SUBJECT"); c.drawString(300,y,"MAX MARKS"); c.drawString(420,y,"OBTAINED"); c.drawString(530,y,"RESULT")
                    y-=20; c.setFont("Helvetica",10); total=max_total=0; passed=True
                    for m in marks:
                        ok=float(m["obtained"])>=float(m["pass_marks"]); passed &= ok
                        c.drawString(65,y,str(m["subject"])[:30]); c.drawString(300,y,str(m["max_marks"])); c.drawString(420,y,str(m["obtained"])); c.drawString(530,y,"PASS" if ok else "FAIL")
                        total+=float(m["obtained"]); max_total+=float(m["max_marks"]); y-=19
                        if y<90: c.showPage(); y=h-80
                    pct=(total/max_total*100) if max_total else 0
                    c.setFont("Helvetica-Bold",11); c.drawString(65,y-12,f"TOTAL: {total:g} / {max_total:g}     PERCENTAGE: {pct:.2f}%     RESULT: {'PASS' if passed and max_total else 'FAIL / NO MARKS'}")
                    c.setFont("Helvetica",9); c.drawString(65,55,f"Marksheet No: {docno}     Issue Date: {vals['issue_date'].get()}")
                c.save(); messagebox.showinfo("PDF generated",f"Saved to:\n{path}")
                if messagebox.askyesno("Open PDF","Open generated PDF now?"): os.startfile(path) if sys.platform=="win32" else webbrowser.open(str(path))
            except ImportError: messagebox.showerror("Missing library","Install dependencies from requirements.txt.")
            except Exception as e: messagebox.showerror("PDF error",str(e))
        ttk.Button(f,text="Generate PDF",command=generate).grid(row=5,column=1,sticky="e",padx=15,pady=18)

    def custom_fields(self):
        self.clear(); self.header("Custom Field Manager","Create extra fields for future use; stored in the database")
        f=tk.Frame(self.main,bg="white"); f.pack(fill="x",padx=25,pady=10)
        mod=tk.StringVar(value="Students"); name=tk.StringVar(); typ=tk.StringVar(value="Text"); req=tk.IntVar()
        for i,(label,var,values) in enumerate([("Module",mod,["Students","Centers","Courses","Subjects"]),("Field Name",name,None),("Field Type",typ,["Text","Number","Date","Dropdown","Checkbox","Radio Button","Multiline Text","Image Upload"])]):
            tk.Label(f,text=label,bg="white").grid(row=i,column=0,padx=12,pady=8,sticky="w")
            (ttk.Combobox(f,textvariable=var,values=values,state="readonly",width=35) if values else ttk.Entry(f,textvariable=var,width=38)).grid(row=i,column=1,padx=12,pady=8)
        ttk.Checkbutton(f,text="Required",variable=req).grid(row=3,column=1,sticky="w",padx=12)
        def add():
            if not name.get().strip(): messagebox.showerror("Required","Enter a field name."); return
            self.store.run("INSERT INTO custom_fields(module,field_name,field_type,required) VALUES(?,?,?,?)",(mod.get(),name.get().strip(),typ.get(),req.get()))
            name.set(""); refresh()
        ttk.Button(f,text="Add Custom Field",command=add).grid(row=4,column=1,sticky="e",padx=12,pady=12)
        holder=tk.Frame(self.main,bg="#eef2f7"); holder.pack(fill="both",expand=True)
        tree=self.make_tree(holder,["id","module","field_name","field_type","required"],self.store.all("SELECT * FROM custom_fields ORDER BY id DESC"))
        def refresh():
            for x in tree.get_children(): tree.delete(x)
            for r in self.store.all("SELECT * FROM custom_fields ORDER BY id DESC"): tree.insert("","end",values=[r[k] for k in ["id","module","field_name","field_type","required"]])
        def delete():
            sel=tree.selection()
            if sel and messagebox.askyesno("Delete","Delete selected custom field?"):
                self.store.run("DELETE FROM custom_fields WHERE id=?",(tree.item(sel[0],"values")[0],)); refresh()
        ttk.Button(f,text="Delete Selected",command=delete).grid(row=5,column=1,sticky="e",padx=12,pady=5)

    def settings(self):
        self.clear(); self.header("Institution Settings","These details are used on generated documents")
        f=tk.Frame(self.main,bg="white"); f.pack(fill="x",padx=25,pady=10)
        keys=[("institution_name","Institution Name"),("address","Address"),("phone","Phone"),("email","Email"),("website","Website"),("registration_no","Registration Number"),("affiliation_no","Affiliation Number"),("principal","Principal / Director Name")]
        vars={}
        for i,(k,l) in enumerate(keys):
            tk.Label(f,text=l,bg="white").grid(row=i,column=0,sticky="w",padx=15,pady=7)
            row=self.store.one("SELECT value FROM settings WHERE key=?",(k,))
            vars[k]=tk.StringVar(value=row["value"] if row else "")
            ttk.Entry(f,textvariable=vars[k],width=55).grid(row=i,column=1,padx=15,pady=7)
        def save():
            for k,v in vars.items(): self.store.run("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(k,v.get()))
            messagebox.showinfo("Saved","Institution settings saved.")
        ttk.Button(f,text="Save Settings",command=save).grid(row=len(keys),column=1,sticky="e",padx=15,pady=15)

    def backup(self):
        self.clear(); self.header("Backup & Restore","Keep a safe copy of your student and payment database")
        f=tk.Frame(self.main,bg="white"); f.pack(fill="x",padx=25,pady=10)
        tk.Label(f,text=f"Current database: {DB}",bg="white",wraplength=850).pack(anchor="w",padx=20,pady=15)
        def make():
            p=filedialog.asksaveasfilename(defaultextension=".db",filetypes=[("SQLite database","*.db")],initialfile=f"smart_marksheet_backup_{date.today()}.db")
            if p:
                self.store.conn.commit(); shutil.copy2(DB,p); messagebox.showinfo("Backup","Backup created successfully.")
        def restore():
            p=filedialog.askopenfilename(filetypes=[("SQLite database","*.db")])
            if p and messagebox.askyesno("Restore","Replace current database with this backup? The app will close."):
                self.store.close(); shutil.copy2(p,DB); messagebox.showinfo("Restore","Backup restored. Reopen the application.")
                self.destroy()
        ttk.Button(f,text="Create Backup",command=make).pack(anchor="w",padx=20,pady=10)
        ttk.Button(f,text="Restore Backup",command=restore).pack(anchor="w",padx=20,pady=10)

    def reports(self):
        self.clear(); self.header("Reports","Export current student and fee data")
        f=tk.Frame(self.main,bg="white"); f.pack(fill="x",padx=25,pady=10)
        ttk.Button(f,text="Export Students to Excel",command=lambda:self.export_excel("Students")).pack(anchor="w",padx=15,pady=10)
        ttk.Button(f,text="Export Centers to Excel",command=lambda:self.export_excel("Centers")).pack(anchor="w",padx=15,pady=10)
        ttk.Button(f,text="Export Courses to Excel",command=lambda:self.export_excel("Courses")).pack(anchor="w",padx=15,pady=10)
        ttk.Button(f,text="Export Payments to Excel",command=lambda:self.export_query_excel("SELECT * FROM payments","payments")).pack(anchor="w",padx=15,pady=10)
        ttk.Button(f,text="Export Examination Marks to Excel",command=lambda:self.export_query_excel("SELECT * FROM marks","marks")).pack(anchor="w",padx=15,pady=10)

    def export_excel(self,module):
        self.export_query_excel(f"SELECT * FROM {TABLES[module]}",module.lower())
    def export_query_excel(self,query,name):
        try:
            from openpyxl import Workbook
            rows=self.store.all(query)
            p=filedialog.asksaveasfilename(defaultextension=".xlsx",initialfile=f"{name}.xlsx",filetypes=[("Excel","*.xlsx")])
            if not p:return
            wb=Workbook(); ws=wb.active; ws.title=name[:31]
            if rows:
                cols=list(rows[0].keys()); ws.append(cols)
                for r in rows: ws.append([r[c] for c in cols])
            wb.save(p); messagebox.showinfo("Export","Excel file exported successfully.")
        except ImportError: messagebox.showerror("Missing library","Install openpyxl using requirements.txt.")
        except Exception as e: messagebox.showerror("Export error",str(e))

    def close_app(self):
        self.store.close(); self.destroy()

if __name__=="__main__":
    App().mainloop()
