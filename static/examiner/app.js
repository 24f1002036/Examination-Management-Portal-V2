Vue.createApp({
  data() { return { dash: {}, exams: [], slots: [], slot: {}, students: [], rubrics: [] }; },
  mounted() { this.load(); },
  methods: {
    async load() {
      this.dash = await api("/api/examiner/dashboard");
      this.exams = await api("/api/examiner/exams");
      this.slots = await api("/api/examiner/slots");
    },
    async addSlot() { await api("/api/examiner/slots", "POST", this.slot); this.slot = {}; this.load(); },
    async editSlot(s) {
      const date = prompt("Date (YYYY-MM-DD)", s.date); if (!date) return;
      const start = prompt("Start time (HH:MM)", s.start_time); if (!start) return;
      const end = prompt("End time (HH:MM)", s.end_time); if (!end) return;
      await api("/api/examiner/slots/" + s.id, "PUT", { date, start_time: start, end_time: end });
      this.load();
    },
    async delSlot(id) { if (confirm("Delete slot?")) { await api("/api/examiner/slots/" + id, "DELETE"); this.load(); } },
    async complete(id) { await api(`/api/examiner/slots/${id}/complete`, "POST"); this.load(); },
    async completeExam(id) { if (confirm("Do you want to mark this exam as completed?")) { await api(`/api/examiner/exams/${id}/complete`, "POST"); this.load(); } },
    async openStudents(s) {
      this.students = await api(`/api/examiner/slots/${s.id}/students`);
      this.rubrics = await api("/api/examiner/rubrics/" + s.exam_id);
      if (!this.students.length) alert("There are currently no students in this slot.");
    },
    async evaluate(s) {
      await api("/api/examiner/evaluate", "POST", { booking_id: s.booking_id, marks: s.marks, remarks: s.remarks });
      alert("Saved"); this.load();
    },
  },
}).mount("#app");
