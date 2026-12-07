# Practical use cases / Πρακτικές εφαρμογές

SG Artifact Guard is Social Growth's own open-source development project under the [MIT license](LICENSE). It is in early development. The scenarios below describe how to evaluate it in an existing workflow; a real authenticated pilot and production adapter remain future work.

## Ελληνικά

### Πού μπορεί να βοηθήσει

Μια agency ή ομάδα περιεχομένου παραδίδει ένα επιλεγμένο creative μαζί με caption και λογαριασμό προορισμού. Αν κάτι αλλάξει μετά το review, χρειάζεται ένας συγκεκριμένος έλεγχος πριν από την παράδοση. Το SG Artifact Guard συγκρίνει τα αρχεία και τα καταγεγραμμένα metadata με το manifest της καταγεγραμμένης απόφασης.

Για developers που φτιάχνουν ροές έγκρισης, η τοπική εκτέλεση, η απουσία runtime dependencies και η έξοδος JSON δίνουν ένα μικρό εργαλείο που μπορούν να ελέγξουν και να δοκιμάσουν. Το εργαλείο δεν μετρά από μόνο του εξοικονόμηση χρόνου ή μείωση λαθών· αυτά χρειάζονται πραγματικό pilot και καταγραφή αποτελεσμάτων.

### Ένα σενάριο σε τέσσερα βήματα

1. **Επιλογή:** Ο υπεύθυνος συγκεντρώνει τη συγκεκριμένη έκδοση των αρχείων και συμπληρώνει caption, προορισμό και λοιπό απαραίτητο context. Το `freeze` δημιουργεί manifest αυτής της επιλογής.
2. **Review:** Ο reviewer εξετάζει τα ίδια υλικά μέσα στο υπάρχον σύστημα της ομάδας. Εξουσιοδοτημένος χειριστής καταγράφει την πραγματική απόφαση με `record` και χρόνο λήξης.
3. **Έλεγχος πριν την παράδοση:** Το `verify` συγκρίνει το package με το receipt. Αλλαγή σε επιλεγμένο αρχείο ή στα καταγεγραμμένα metadata επιστρέφει σφάλμα. Το περιβάλλον workflow πρέπει να σταματά τη συνέχεια και να ειδοποιεί τον υπεύθυνο.
4. **Ελεγχόμενη συνέχεια:** Το υπάρχον σύστημα ελέγχει την ισχύουσα εξουσιοδότηση, χρησιμοποιεί το ίδιο προστατευμένο snapshot και καταγράφει την παράδοση. Μια αλλαγή επιστρέφει σε νέο review, manifest και receipt.

### Τι υπάρχει και τι χρειάζεται

Το CLI ήδη δημιουργεί manifests, ελέγχει περιεχόμενο και metadata, καταγράφει αποφάσεις χωρίς ψηφιακή υπογραφή και επαληθεύει αντιστοίχιση, καταγεγραμμένη απόφαση έγκρισης και λήξη. Το [synthetic demo](demo.py) εκτελείται τοπικά χωρίς account ή API key.

Το σύστημα που φιλοξενεί τη ροή εργασίας αναλαμβάνει ταυτοποίηση, δικαιώματα πρόσβασης, ανάκληση εγκρίσεων, πλήρες context, προστατευμένη αποθήκευση, ειδοποιήσεις και πραγματική δημοσίευση. Ένα receipt δεν αποδεικνύει ταυτότητα, δικαιώματα χρήσης ή άδεια δημοσίευσης. Ελέγχονται μόνο τα επιλεγμένα αρχεία· ισχύουν τα [όρια ασφαλείας](SECURITY.md).

### Προαιρετική υποστήριξη από τη Social Growth

Ο κώδικας χρησιμοποιείται ανεξάρτητα σύμφωνα με την MIT άδεια. Για μια συγκεκριμένη ανάγκη μπορούν να συμφωνηθούν χωριστά:

- **Goods — εφάπαξ:** Χαρτογράφηση μίας ροής, ορισμός metadata και υπευθύνων, setup και οδηγός λειτουργίας. Adapter ή integration χρειάζονται ξεχωριστό τεχνικό έλεγχο και συμφωνημένο custom scope.
- **Services — προαιρετικά επαναλαμβανόμενα:** Συντήρηση της συμφωνημένης διασύνδεσης, παρακολούθηση σφαλμάτων εφόσον έχουν εγκατασταθεί logs/alerts και επανέλεγχος μετά από αλλαγές.

Η πρόταση ορίζει τα διαθέσιμα συστήματα, την απαιτούμενη πρόσβαση, τα παραδοτέα, τον χρόνο, τους ελέγχους αποδοχής και τις εφάπαξ, μηνιαίες ή τρίτες χρεώσεις. Η υλοποίηση ξεκινά μετά την αποδοχή του συγκεκριμένου αντικειμένου. Επόμενο χρήσιμο βήμα είναι ένα περιορισμένο pilot με πραγματικό review και feedback χειριστή.

## English

### Where it can help

An agency or content team hands over selected creative files, a caption, and a destination account. A consistency check can make subsequent changes visible before that handoff proceeds. SG Artifact Guard checks those selected files and recorded metadata against the manifest bound to a recorded review decision.

For developers building approval workflows, local execution, zero runtime dependencies, and JSON output provide a small component to inspect and evaluate. Any reduction in rework or handoff errors is a pilot objective that needs measurement.

### A four-step scenario

1. **Select:** The operator chooses an exact file revision and records all relevant context. `freeze` creates its manifest.
2. **Review:** A reviewer examines those materials through the team's existing authenticated process. An authorized operator uses `record` to capture the actual decision and expiry.
3. **Check:** Immediately before handoff, `verify` checks the package and receipt. Changes to selected files or recorded metadata return an error. The host workflow must stop progression and notify its owner.
4. **Continue:** The host checks current authorization, acts on the same protected snapshot, and records the outcome. Changed materials return for review with a new manifest and receipt.

### Available now and required around it

The CLI creates manifests, checks files and context, records unsigned decisions, and verifies binding, the recorded approval decision, and expiry. The [README](README.md) provides commands for a synthetic local trial.

Identity, permissions, revocation, complete metadata, protected storage, alerts, and publishing belong to the host system. Only selected artifacts are checked. A matching receipt does not authenticate a reviewer or establish publication rights; see the [protocol](PROTOCOL.md) and [security boundaries](SECURITY.md).

### Optional implementation help

The MIT project can be used independently. Social Growth can scope separate support around a specific workflow:

- **Goods — one-off:** Workflow mapping, metadata and ownership definitions, setup, and an operating guide. A custom adapter or integration requires a technical assessment and an agreed scope.
- **Services — optional recurring:** Maintenance of the agreed integration, error monitoring where logging and alerts are installed, and retesting after changes.

The proposal sets out systems, required access, deliverables, schedule, acceptance checks, and any setup, recurring, or third-party costs. Implementation starts after that scope is accepted. An authenticated internal pilot and operator feedback should establish the next integration need.

## Evidence and next steps / Τεκμήρια και επόμενο βήμα

Development evidence for the [v0.1.1 prerelease](https://github.com/socialgrowthgr-ship-it/sg-artifact-guard/releases/tag/v0.1.1) includes a 26-test suite and a [successful CI run across four jobs](https://github.com/socialgrowthgr-ship-it/sg-artifact-guard/actions/runs/47776642025). Operational outcomes require a real pilot. Feedback should guide future regression coverage, documentation, and community contributions.

For workflow support / Για υποστήριξη συγκεκριμένης ροής: [Social Growth — Digital Ecosystem Architecture](https://socialgrowth.gr) · [info@socialgrowth.gr](mailto:info@socialgrowth.gr).

For reproducible issues or contributions / Για αναπαραγώγιμα προβλήματα ή συνεισφορές: [CONTRIBUTING.md](CONTRIBUTING.md).
