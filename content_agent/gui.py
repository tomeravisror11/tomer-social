"""Professional GUI wrapper for the Content Agent CRM."""
import contextlib
import io
import os
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, simpledialog, ttk

import database as db
import analytics_cli as analytics_cli
import calendar_cli as calendar_cli
import planner_cli as planner_cli
import research_cli as research_cli
import seo_cli as seo_cli
import security_cli as security_cli
from agent import ContentAgent
from brand_voice import BrandVoice
from content_calendar import ContentCalendar
from crm import _load_active_brand
from planner_agent import PlannerAgent
from research_agent import ResearchAgent
from seo_agent import SEOAgent

PLATFORMS = ["instagram", "facebook", "tiktok", "linkedin"]


class ActionFrame(ttk.LabelFrame):
    def __init__(self, parent, title):
        super().__init__(parent, text=title, padding=(12, 12))


class CRMGui(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Content Agent CRM")
        self.geometry("1120x720")
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure("TButton", padding=8)
        self.style.configure("TLabel", padding=4)
        self.create_widgets()
        db.init_db()
        self.update_status()

    def create_widgets(self):
        main_frame = ttk.Frame(self, padding=12)
        main_frame.pack(fill="both", expand=True)

        sidebar = ttk.Frame(main_frame)
        sidebar.grid(row=0, column=0, sticky="ns", padx=(0, 12))

        content = ttk.Frame(main_frame)
        content.grid(row=0, column=1, sticky="nsew")
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(0, weight=1)

        logo = ttk.Label(sidebar, text="Content Agent", font=(None, 20, "bold"))
        logo.pack(pady=(0, 16))

        actions = [
            ("Create content", self.open_content_creation),
            ("Calendar", self.open_calendar_menu),
            ("Research", self.open_research_menu),
            ("SEO & Hashtags", self.open_seo_menu),
            ("Security", self.open_security_menu),
            ("Analytics", self.open_analytics_menu),
            ("Feature Planner", self.open_planner_menu),
            ("Brand settings", self.open_settings_menu),
        ]
        for title, command in actions:
            ttk.Button(sidebar, text=title, command=command).pack(fill="x", pady=6)

        status_frame = ActionFrame(sidebar, "System status")
        status_frame.pack(fill="x", pady=(20, 6))
        self.status_label = ttk.Label(status_frame, text="Loading...", justify="left")
        self.status_label.pack(fill="x")

        self.api_label = ttk.Label(status_frame, text="API key: checking...", justify="left")
        self.api_label.pack(fill="x", pady=(8, 0))

        content.columnconfigure(0, weight=1)
        content.rowconfigure(0, weight=1)

        notebook = ttk.Notebook(content)
        notebook.grid(row=0, column=0, sticky="nsew")

        self.output_tab = ttk.Frame(notebook)
        self.log_tab = ttk.Frame(notebook)

        notebook.add(self.output_tab, text="Dashboard")
        notebook.add(self.log_tab, text="Activity log")

        self.output_box = scrolledtext.ScrolledText(self.output_tab, wrap="word", font=("Consolas", 10), state="disabled")
        self.output_box.pack(fill="both", expand=True, padx=8, pady=8)

        self.log_box = scrolledtext.ScrolledText(self.log_tab, wrap="word", font=("Consolas", 10), state="disabled")
        self.log_box.pack(fill="both", expand=True, padx=8, pady=8)

        footer = ttk.Frame(content)
        footer.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        footer.columnconfigure(0, weight=1)

        ttk.Button(footer, text="Refresh", command=self.update_status).grid(row=0, column=0, sticky="w")
        ttk.Button(footer, text="Clear logs", command=self.clear_output).grid(row=0, column=1, sticky="e")

    def set_api_status(self):
        has_key = bool(os.environ.get("ANTHROPIC_API_KEY"))
        self.api_label.config(text=f"API key: {'present' if has_key else 'missing'}")

    def clear_output(self):
        self.output_box.configure(state="normal")
        self.output_box.delete("1.0", tk.END)
        self.output_box.configure(state="disabled")
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", tk.END)
        self.log_box.configure(state="disabled")

    def append_output(self, text: str):
        self.output_box.configure(state="normal")
        self.output_box.insert(tk.END, text)
        self.output_box.see(tk.END)
        self.output_box.configure(state="disabled")

        self.log_box.configure(state="normal")
        self.log_box.insert(tk.END, text)
        self.log_box.see(tk.END)
        self.log_box.configure(state="disabled")

    def capture(self, fn, *args, **kwargs):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            try:
                result = fn(*args, **kwargs)
            except Exception as exc:
                print(f"ERROR: {exc}")
                result = None
        text = buffer.getvalue()
        return text, result

    def update_status(self):
        db.init_db()
        stats = db.get_system_stats()
        brand = _load_active_brand()
        self.status_label.config(text=(
            f"Brand: {brand.brand_name} ({brand.industry})\n"
            f"Language: {brand.language}\n"
            f"Posts: {stats['total_posts']} | Published: {stats['published_posts']} | Research: {stats['total_research_reports']} | SEO: {stats['total_seo_reports']}"
        ))
        self.set_api_status()

    def validate_platforms(self, platforms):
        if not platforms:
            return PLATFORMS
        platforms = [p.strip().lower() for p in platforms.split(",") if p.strip()]
        invalid = [p for p in platforms if p not in PLATFORMS]
        if invalid:
            messagebox.showerror("Invalid platforms", f"Unknown platforms: {invalid}\nUse: {', '.join(PLATFORMS)}")
            return None
        return platforms

    def open_content_creation(self):
        window = tk.Toplevel(self)
        window.title("Content Creation")
        window.geometry("420x420")

        ttk.Label(window, text="Topic / Campaign:").pack(anchor="w", padx=12, pady=(12, 4))
        topic_entry = ttk.Entry(window)
        topic_entry.pack(fill="x", padx=12)

        ttk.Label(window, text="Platforms (comma-separated or blank for all):").pack(anchor="w", padx=12, pady=(12, 4))
        platform_entry = ttk.Entry(window)
        platform_entry.pack(fill="x", padx=12)
        platform_entry.insert(0, ",".join(PLATFORMS))

        ttk.Label(window, text="Save drafts to calendar:").pack(anchor="w", padx=12, pady=(12, 4))
        save_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(window, text="Save drafts after generation", variable=save_var).pack(anchor="w", padx=12)

        def run():
            topic = topic_entry.get().strip()
            platforms = self.validate_platforms(platform_entry.get())
            if not topic or platforms is None:
                messagebox.showwarning("Validation", "Topic and valid platforms are required.")
                return
            brand = _load_active_brand()
            api_key = os.environ.get("ANTHROPIC_API_KEY")
            output, result = self.capture(ContentAgent(api_key=api_key, brand_voice=brand).generate, topic=topic, platforms=platforms)
            self.append_output(output)
            if result and result.platforms and save_var.get():
                out_save, saved = self.capture(ContentCalendar(brand_voice=brand).save_result, result)
                self.append_output(out_save)
                if saved:
                    self.append_output(f"Saved drafts: {[p.id for p in saved]}\n")
            self.update_status()
            window.destroy()

        ttk.Button(window, text="Generate", command=run).pack(side="bottom", pady=18)

    def open_calendar_menu(self):
        window = tk.Toplevel(self)
        window.title("Content Calendar")
        window.geometry("420x520")

        ttk.Label(window, text="Select calendar action:", font=(None, 12, "bold")).pack(anchor="w", padx=12, pady=12)
        actions = [
            ("List all posts", lambda: self._calendar_action(calendar_cli.cmd_list)),
            ("List drafts", lambda: self._calendar_action(calendar_cli.cmd_list, status=calendar_cli.PostStatus.DRAFT)),
            ("List scheduled", lambda: self._calendar_action(calendar_cli.cmd_list, status=calendar_cli.PostStatus.SCHEDULED)),
            ("View post by ID", self._calendar_view),
            ("Schedule post", self._calendar_schedule),
            ("Mark published", self._calendar_publish),
            ("Delete post", self._calendar_delete),
            ("Month view", self._calendar_month),
        ]
        for label, command in actions:
            ttk.Button(window, text=label, command=command).pack(fill="x", padx=12, pady=4)

    def _calendar_action(self, fn, **kwargs):
        out, _ = self.capture(fn, **kwargs)
        self.append_output(out)
        self.update_status()

    def _calendar_view(self):
        pid = simpledialog.askinteger("View post", "Post ID:", parent=self)
        if pid is not None:
            out, _ = self.capture(calendar_cli.cmd_view, pid)
            self.append_output(out)

    def _calendar_schedule(self):
        pid = simpledialog.askinteger("Schedule post", "Post ID:", parent=self)
        if pid is None:
            return
        when = simpledialog.askstring("Schedule post", "Date & time (YYYY-MM-DD HH:MM):", parent=self)
        if when:
            out, _ = self.capture(calendar_cli.cmd_schedule, pid, when)
            self.append_output(out)
            self.update_status()

    def _calendar_publish(self):
        pid = simpledialog.askinteger("Publish post", "Post ID:", parent=self)
        if pid is not None:
            out, _ = self.capture(calendar_cli.cmd_publish, pid)
            self.append_output(out)
            self.update_status()

    def _calendar_delete(self):
        pid = simpledialog.askinteger("Delete post", "Post ID:", parent=self)
        if pid is not None and messagebox.askyesno("Delete post", f"Delete post #{pid}?"):
            out, _ = self.capture(calendar_cli.cmd_delete, pid)
            self.append_output(out)
            self.update_status()

    def _calendar_month(self):
        year = simpledialog.askinteger("Month view", "Year:", parent=self, initialvalue=2026)
        month = simpledialog.askinteger("Month view", "Month (1-12):", parent=self, initialvalue=1)
        if year is not None and month is not None:
            out, _ = self.capture(calendar_cli.cmd_month, year, month)
            self.append_output(out)

    def open_research_menu(self):
        window = tk.Toplevel(self)
        window.title("Market Research")
        window.geometry("460x520")

        ttk.Label(window, text="Research request", font=(None, 12, "bold")).pack(anchor="w", padx=12, pady=12)

        entries = {}
        fields = [
            ("industry", "Industry (e.g. ספורט ואופנה)"),
            ("topic", "Research topic"),
            ("audience", "Target audience"),
            ("competitors", "Competitors (comma-separated, optional)"),
            ("language", "Language"),
        ]
        for key, label in fields:
            ttk.Label(window, text=label).pack(anchor="w", padx=12, pady=(8, 2))
            entry = ttk.Entry(window)
            entry.pack(fill="x", padx=12)
            if key == "language":
                entry.insert(0, "Hebrew")
            entries[key] = entry

        ttk.Label(window, text="Platforms (comma-separated or blank for all):").pack(anchor="w", padx=12, pady=(12, 2))
        platform_entry = ttk.Entry(window)
        platform_entry.pack(fill="x", padx=12)
        platform_entry.insert(0, ",".join(PLATFORMS))

        def run():
            industry = entries["industry"].get().strip()
            topic = entries["topic"].get().strip()
            audience = entries["audience"].get().strip()
            competitors = [c.strip() for c in entries["competitors"].get().split(",") if c.strip()]
            language = entries["language"].get().strip() or "Hebrew"
            platforms = self.validate_platforms(platform_entry.get())
            if not industry or not topic or not audience or platforms is None:
                messagebox.showwarning("Validation", "Please fill all required fields and valid platforms.")
                return
            api_key = os.environ.get("ANTHROPIC_API_KEY")
            output, report = self.capture(
                ResearchAgent(api_key=api_key).research,
                industry=industry,
                topic=topic,
                target_audience=audience,
                platforms=platforms,
                competitors=competitors,
                language=language,
            )
            self.append_output(output)
            if report:
                report_id = db.insert_research_report(report)
                self.append_output(f"Saved research report #{report_id}.\n")
            self.update_status()
            window.destroy()

        ttk.Button(window, text="Run research", command=run).pack(side="bottom", pady=16)

    def open_seo_menu(self):
        window = tk.Toplevel(self)
        window.title("SEO & Hashtags")
        window.geometry("460x520")

        ttk.Label(window, text="SEO analysis request", font=(None, 12, "bold")).pack(anchor="w", padx=12, pady=12)

        entries = {}
        fields = [
            ("topic", "Topic"),
            ("industry", "Industry"),
            ("language", "Language"),
        ]
        for key, label in fields:
            ttk.Label(window, text=label).pack(anchor="w", padx=12, pady=(8, 2))
            entry = ttk.Entry(window)
            entry.pack(fill="x", padx=12)
            if key == "language":
                entry.insert(0, "Hebrew")
            entries[key] = entry

        ttk.Label(window, text="Platforms (comma-separated or blank for all):").pack(anchor="w", padx=12, pady=(12, 2))
        platform_entry = ttk.Entry(window)
        platform_entry.pack(fill="x", padx=12)
        platform_entry.insert(0, ",".join(PLATFORMS))

        ttk.Label(window, text="Optional content sample:").pack(anchor="w", padx=12, pady=(12, 2))
        sample_text = scrolledtext.ScrolledText(window, height=10, wrap="word")
        sample_text.pack(fill="both", padx=12, pady=(0, 12), expand=True)

        def run():
            topic = entries["topic"].get().strip()
            industry = entries["industry"].get().strip()
            language = entries["language"].get().strip() or "Hebrew"
            sample = sample_text.get("1.0", tk.END).strip() or None
            platforms = self.validate_platforms(platform_entry.get())
            if not topic or not industry or platforms is None:
                messagebox.showwarning("Validation", "Topic, industry and platforms are required.")
                return
            api_key = os.environ.get("ANTHROPIC_API_KEY")
            output, report = self.capture(
                SEOAgent(api_key=api_key).analyze,
                topic=topic,
                industry=industry,
                platforms=platforms,
                content_sample=sample,
                language=language,
            )
            self.append_output(output)
            if report:
                report_id = db.insert_seo_report(report)
                self.append_output(f"Saved SEO report #{report_id}.\n")
            self.update_status()
            window.destroy()

        ttk.Button(window, text="Run SEO analysis", command=run).pack(side="bottom", pady=16)

    def open_security_menu(self):
        window = tk.Toplevel(self)
        window.title("Security & Audit")
        window.geometry("420x420")

        ttk.Label(window, text="Security checks", font=(None, 12, "bold")).pack(anchor="w", padx=12, pady=12)
        actions = [
            ("Full security report", lambda: self._security_action(security_cli.cmd_report)),
            ("Scan all draft posts", lambda: self._security_action(security_cli.cmd_scan)),
            ("Scan a specific post", self._security_scan_post),
            ("View audit log", self._security_view_log),
        ]
        for label, command in actions:
            ttk.Button(window, text=label, command=command).pack(fill="x", padx=12, pady=6)

    def _security_action(self, fn, *args, **kwargs):
        out, _ = self.capture(fn, *args, **kwargs)
        self.append_output(out)
        self.update_status()

    def _security_scan_post(self):
        pid = simpledialog.askinteger("Scan post", "Post ID:", parent=self)
        if pid is not None:
            out, _ = self.capture(security_cli.cmd_scan, pid)
            self.append_output(out)

    def _security_view_log(self):
        n = simpledialog.askinteger("Audit log", "How many entries?", parent=self, initialvalue=50)
        if n is not None:
            out, _ = self.capture(security_cli.cmd_log, n)
            self.append_output(out)

    def open_analytics_menu(self):
        window = tk.Toplevel(self)
        window.title("Analytics")
        window.geometry("420x440")

        ttk.Label(window, text="Analytics tasks", font=(None, 12, "bold")).pack(anchor="w", padx=12, pady=12)
        actions = [
            ("Full analytics report", lambda: self._analytics_action(analytics_cli.cmd_report)),
            ("Record metrics", self._analytics_record_metrics),
            ("Top posts by engagement", lambda: self._analytics_action(analytics_cli.cmd_top, 5)),
            ("Platform comparison", lambda: self._analytics_action(analytics_cli.cmd_platforms)),
        ]
        for label, command in actions:
            ttk.Button(window, text=label, command=command).pack(fill="x", padx=12, pady=6)

    def _analytics_action(self, fn, *args, **kwargs):
        out, _ = self.capture(fn, *args, **kwargs)
        self.append_output(out)

    def _analytics_record_metrics(self):
        pid = simpledialog.askinteger("Record metrics", "Post ID:", parent=self)
        if pid is None:
            return
        values = {}
        for label in ["Views", "Likes", "Comments", "Shares", "Saves", "Clicks"]:
            values[label.lower()] = simpledialog.askinteger("Record metrics", f"{label}:", parent=self, initialvalue=0)
        out, _ = self.capture(
            analytics_cli.cmd_record,
            pid,
            values["views"] or 0,
            values["likes"] or 0,
            values["comments"] or 0,
            values["shares"] or 0,
            values["saves"] or 0,
            values["clicks"] or 0,
        )
        self.append_output(out)

    def open_planner_menu(self):
        window = tk.Toplevel(self)
        window.title("Feature Planner")
        window.geometry("480x420")

        ttk.Label(window, text="Feature Planner", font=(None, 12, "bold")).pack(anchor="w", padx=12, pady=12)
        ttk.Label(window, text="Describe the feature you want to build:", anchor="w").pack(fill="x", padx=12)

        feature_text = scrolledtext.ScrolledText(window, height=6, wrap="word")
        feature_text.pack(fill="x", padx=12, pady=8)

        run_agents_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            window,
            text="Run sub-agents for context (Research + SEO + Security)",
            variable=run_agents_var,
        ).pack(anchor="w", padx=12)

        def _run_plan():
            feature = feature_text.get("1.0", "end").strip()
            if not feature:
                messagebox.showwarning("Input required", "Please describe the feature.")
                return
            brand = _load_active_brand()
            window.destroy()

            def _plan():
                agent = PlannerAgent()
                report = agent.plan(
                    feature_description=feature,
                    industry=brand.industry,
                    target_audience=brand.target_audience,
                    brand_name=brand.brand_name,
                    language=brand.language,
                    run_sub_agents=run_agents_var.get(),
                )
                import io, contextlib
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    report.print()
                return buf.getvalue(), None

            out, _ = self.capture(_plan)
            self.append_output(out)

        ttk.Button(window, text="Generate Plan", command=_run_plan).pack(pady=12, padx=12, fill="x")

        ttk.Separator(window).pack(fill="x", padx=12, pady=4)
        ttk.Label(window, text="Saved plans", font=(None, 10, "bold")).pack(anchor="w", padx=12)
        saved_actions = [
            ("List saved plans", lambda: self.append_output(self.capture(planner_cli.cmd_list)[0])),
        ]
        for label, command in saved_actions:
            ttk.Button(window, text=label, command=command).pack(fill="x", padx=12, pady=4)

    def open_settings_menu(self):
        brand = _load_active_brand()
        window = tk.Toplevel(self)
        window.title("Brand Voice Settings")
        window.geometry("520x520")

        fields = [
            ("Brand name", brand.brand_name),
            ("Industry", brand.industry),
            ("Tone", brand.tone),
            ("Target audience", brand.target_audience),
            ("Language", brand.language),
            ("Core values (comma-separated)", ", ".join(brand.key_values)),
            ("Avoid phrases (comma-separated)", ", ".join(brand.avoid)),
        ]
        entries = {}
        for label, value in fields:
            ttk.Label(window, text=label).pack(anchor="w", padx=12, pady=(10, 2))
            entry = ttk.Entry(window)
            entry.pack(fill="x", padx=12)
            entry.insert(0, value)
            entries[label] = entry

        def save():
            brand_name = entries["Brand name"].get().strip()
            industry = entries["Industry"].get().strip()
            tone = entries["Tone"].get().strip()
            audience = entries["Target audience"].get().strip()
            language = entries["Language"].get().strip()
            key_values = [v.strip() for v in entries["Core values (comma-separated)"].get().split(",") if v.strip()]
            avoid = [v.strip() for v in entries["Avoid phrases (comma-separated)"].get().split(",") if v.strip()]
            if not brand_name or not industry or not tone or not audience:
                messagebox.showwarning("Validation", "Brand name, industry, tone and audience are required.")
                return
            db.save_brand(BrandVoice(
                brand_name=brand_name,
                industry=industry,
                tone=tone,
                target_audience=audience,
                key_values=key_values,
                language=language or "Hebrew",
                avoid=avoid,
            ))
            self.update_status()
            messagebox.showinfo("Saved", "Brand voice updated successfully.")
            window.destroy()

        ttk.Button(window, text="Save settings", command=save).pack(side="bottom", pady=16)


def main():
    app = CRMGui()
    app.mainloop()


if __name__ == "__main__":
    main()
