const charts = {};   // Keep chart objects outside Vue.

Vue.createApp({
  data() {
    return {
      tabs: ["Dashboard", "Courses", "Exams", "Examiners", "Students", "Slots", "Bookings", "Reports"],
      tab: "Dashboard", search: "", month: "",
      stats: {}, courses: [], exams: [], examiners: [], students: [], slots: [], bookings: [], rubrics: [],
      course: {}, exam: {}, examiner: {}, rub: {},
    };
  },
  watch: { tab() { this.search = ""; this.load(); } },
  mounted() { this.load(); },
  methods: {
    async load() {
      const t = this.tab, q = "?q=" + this.search;
      this.stats = await api("/api/admin/stats");
      if (t == "Dashboard") this.drawCharts();
      if (["Courses", "Exams"].includes(t)) this.courses = await api("/api/admin/courses");
      if (["Exams", "Bookings", "Slots"].includes(t)) this.exams = await api("/api/admin/exams" + q);
      if (["Examiners", "Slots"].includes(t)) this.examiners = await api("/api/admin/examiners");
      if (t == "Students") this.students = await api("/api/admin/students" + q);
      if (["Slots", "Bookings"].includes(t)) this.slots = await api("/api/admin/slots");
      if (t == "Bookings") this.bookings = await api("/api/admin/bookings" + q);
    },
    async drawCharts() {
      const d = await api("/api/admin/charts");
      await this.$nextTick();
      this.makeChart("c1", "bar", "Popular examinations", d.popular);
      this.makeChart("c2", "bar", "Examiner workload", d.workload);
      this.makeChart("c3", "line", "Booking trend", d.trend);
    },
    makeChart(id, type, label, d) {
      const el = document.getElementById(id);
      if (!el) return;
      if (charts[id]) charts[id].destroy();
      charts[id] = new Chart(el, { type, data: { labels: d.labels, datasets: [{ label, data: d.values }] } });
    },
    async saveForm(name, key) {                    // Update if an ID exists; otherwise, add a new record.
      const f = this[key];
      await api("/api/admin/" + name + (f.id ? "/" + f.id : ""), f.id ? "PUT" : "POST", f);
      this[key] = {};
      this.load();
    },
    async save(name, item) { await api("/api/admin/" + name + "/" + item.id, "PUT", item); },
    async del(name, id) { if (confirm("Sure?")) { await api("/api/admin/" + name + "/" + id, "DELETE"); this.load(); } },
    async publish(id) { const r = await api("/api/admin/publish/" + id, "POST"); alert(r.message); },
    async addRubric() { await api("/api/admin/rubrics", "POST", this.rub); this.loadRubrics(); },
    async loadRubrics() { this.rubrics = await api("/api/admin/rubrics/" + this.rub.exam_id); },
    async delRubric(id) { await api("/api/admin/rubrics/item/" + id, "DELETE"); this.loadRubrics(); },
    async changeExaminer(id, eid) { if (eid) { await api(`/api/admin/slots/${id}/examiner`, "PUT", { examiner_id: eid }); this.load(); } },
    async reschedule(s) { await api("/api/admin/slots/" + s.id, "PUT", s); alert("Rescheduled"); },
    async moveBooking(id, sid) { if (sid) { await api(`/api/admin/bookings/${id}/move`, "PUT", { slot_id: sid }); this.load(); } },
    openReport() { window.open('/api/admin/report?month=' + this.month); },
    async sendReport() { const r = await api("/api/admin/report/send", "POST", { month: this.month }); alert(r.message); },
  },
}).mount("#app");
