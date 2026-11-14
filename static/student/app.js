Vue.createApp({
  data() {
    return { tabs: ["Dashboard", "Exams", "My Bookings", "Results", "Profile"], tab: "Dashboard", search: "",
             dash: {}, exams: [], slots: [], bookings: [], results: [], profile: {}, notes: [] };
  },
  watch: { tab() { this.load(); } },
  mounted() {
    this.load();
    this.loadNotes();
    setInterval(this.loadNotes, 5000);        // To display export and reminder notifications.
  },
  methods: {
    async load() {
      if (this.tab == "Dashboard") this.dash = await api("/api/student/dashboard");
      if (this.tab == "Exams") this.exams = await api("/api/student/exams?q=" + this.search);
      if (this.tab == "My Bookings") this.bookings = await api("/api/student/bookings");
      if (this.tab == "Results") this.results = await api("/api/student/results");
      if (this.tab == "Profile") this.profile = await api("/api/student/profile");
    },
    async loadNotes() { this.notes = await api("/api/student/notifications"); },
    async showSlots(e) {
      this.slots = await api(`/api/student/exams/${e.id}/slots`);
      if (!this.slots.length) alert("No slots are currently available.");
    },
    async book(id) {
      if (!confirm("Do you want to book this slot?")) return;
      await api("/api/student/book", "POST", { slot_id: id });
      this.slots = []; this.tab = "My Bookings"; this.loadNotes();
    },
    async cancel(id) {
      if (confirm("Cancel booking?")) { await api("/api/student/cancel/" + id, "POST"); this.load(); this.loadNotes(); }
    },
    async exportCsv() { const r = await api("/api/student/export", "POST"); alert(r.message); },
    async saveProfile() { await api("/api/student/profile", "PUT", this.profile); alert("Updated"); },
  },
}).mount("#app");
