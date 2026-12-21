// Create a deck from a species list, a taxon, or a place.
function NewDeckView() {
  const app = document.getElementById("app");
  app.innerHTML = `
    <div class="page-narrow"><h1>New deck</h1>
    <p class="muted">Or pick a <a href="#/gallery">ready-made deck</a>: garden birds, safari mammals, reef fish and more.</p>
    <form id="deck-form" class="card form">
      <label>Deck name <input name="name" required placeholder="e.g. UK thrushes"></label>

      <fieldset class="tabs">
        <legend>Build it from</legend>
        <label><input type="radio" name="source_type" value="taxon" checked> A group (taxon)</label>
        <label><input type="radio" name="source_type" value="list"> A species list</label>
        <label><input type="radio" name="source_type" value="place"> Common species in a place</label>
      </fieldset>

      <div data-for="list">
        <label>Species, one per line (scientific or common names, or iNat taxon ids)
          <textarea name="species" rows="8" placeholder="Turdus merula&#10;Song Thrush&#10;Turdus viscivorus"></textarea>
        </label>
        <label class="file-label">…or load a .txt / .csv file (first column is used)
          <input type="file" id="species-file" accept=".txt,.csv,text/plain,text/csv">
        </label>
        <p class="muted small" id="name-count"></p>
      </div>

      <div data-for="taxon place">
        <label><span data-for="taxon">Groups (one or more)</span><span data-for="place">Only these groups (optional)</span>
          <input id="taxon-q" autocomplete="off" placeholder="Search, e.g. Turdus, Fungi, Odonata">
          <ul id="taxon-results" class="ac"></ul>
        </label>
        <div id="taxon-picked" class="picked muted"></div>
      </div>

      <div>
        <label><span data-for="place">Place</span><span data-for="list taxon">Focus on a place (optional, photos and distractors come from here)</span>
          <input id="place-q" autocomplete="off" placeholder="Search, e.g. United Kingdom, Yosemite">
          <ul id="place-results" class="ac"></ul>
        </label>
        <div id="place-picked" class="picked muted"></div>
      </div>

      <div class="row wrap">
        <label data-for="taxon place">Number of species
          <input type="number" name="limit" value="30" min="2" max="5000">
        </label>
      </div>

      <details class="more-options" id="more-options">
        <summary>More options <span class="muted small" id="options-summary"></span></summary>
        <p class="muted small">The defaults are fine to start with. You can change these later under <b>Edit</b>, except leaving out introduced species.</p>
        <div class="row wrap">
          <label>How you answer
            <select name="answer_mode">
              <option value="choices" selected>Multiple choice</option>
              <option value="photos">Pick the photo</option>
              <option value="typed">Type the name (harder)</option>
            </select>
          </label>
          <label>New species per day
            <input type="number" name="new_per_day" value="20" min="0" max="500">
          </label>
          <label>Choices per question
            <select name="num_choices"><option selected>4</option><option>5</option><option>6</option></select>
          </label>
          <label>Which photos
            <select name="photo_choice">
              <option value="any" selected>Any: favourites make no difference (best for learning)</option>
              <option value="mixed">Mixed: well-liked photos more often</option>
              <option value="best">Best first: most-favourited photos first</option>
            </select>
          </label>
          <label>New species order
            <select name="new_order">${NEW_ORDER_OPTIONS.map(([v, t]) => `<option value="${v}">${t}</option>`).join("")}</select>
          </label>
          <label>Wrong answers from
            <select name="answer_source">
              <option value="anywhere" selected>Lookalikes from anywhere</option>
              <option value="mostly_deck">Mostly this deck (lookalikes only if it runs short)</option>
              <option value="deck">Only this deck (small decks show fewer choices)</option>
            </select>
          </label>
        </div>
        <label class="check"><input type="checkbox" name="hide_dead" checked>
          Hide photos of dead organisms (observations that iNaturalist users tagged "Dead")</label>
        <label class="check"><input type="checkbox" name="introduce_new" checked>
          Meet each new species after its first question (photos, description and lookalikes)</label>
        <label class="check"><input type="checkbox" name="scientific_names">
          Scientific names only: hide common names, to learn the scientific ones</label>
        <label class="check" data-for="taxon place"><input type="checkbox" name="skip_introduced" checked>
          Leave out introduced species (where iNaturalist's checklists say so)</label>
      </details>

      <div class="create-row"><button class="btn primary" type="submit">Create deck</button></div>
      <p id="form-status" class="muted"></p>
    </form></div>`;
  // The first time someone opens this page, walk them through the form (skippable).
  if (typeof Tutorial !== "undefined") setTimeout(() => Tutorial.maybeStartNewDeck(), 0);

  const form = document.getElementById("deck-form");
  let taxa = [], place = null;     // groups chosen (0.9.11: more than one, e.g. two moth families)

  // Name the deck after its groups ("Thrushes and Robins"), unless you've typed your own name.
  let autoName = "";
  function nameAfterGroups() {
    const n = taxa.map((x) => x.common_name || x.name).join(" and ");
    if (!form.name.value || form.name.value === autoName) form.name.value = n;
    autoName = n;
  }

  function showTaxa() {
    const box = document.getElementById("taxon-picked");
    box.innerHTML = taxa.length ? `Chosen: ${taxa.map((t, i) =>
      `<span class="chip">${taxonLabel(t)} (${esc(t.rank)}) <a href="#" data-drop="${i}" title="Remove" aria-label="Remove">×</a></span>`).join(" ")}
      ${taxa.length === 1 ? `<span class="small">Add another group to mix them in one deck.</span>` : ""}` : "";
    box.querySelectorAll("[data-drop]").forEach((a) => a.onclick = (e) => {
      e.preventDefault(); taxa.splice(+a.dataset.drop, 1); showTaxa(); nameAfterGroups();
    });
  }

  function showFor() {
    const type = form.source_type.value;
    form.querySelectorAll("[data-for]").forEach((el) => {
      el.style.display = el.dataset.for.split(" ").includes(type) ? "" : "none";
    });
  }
  form.querySelectorAll("[name=source_type]").forEach((r) => r.addEventListener("change", () => { showFor(); showSummary(); }));
  showFor();

  // "More options" is closed by default: show what you'll get next to its heading.
  function showSummary() {
    const changed = [];
    if (form.photo_choice.value !== "any") changed.push("photos: " + form.photo_choice.selectedOptions[0].text.split(":")[0].toLowerCase());
    if (form.new_order.value !== "common") changed.push("order: " + form.new_order.selectedOptions[0].text.toLowerCase());
    if (form.answer_source.value !== "anywhere") changed.push("wrong answers: " + form.answer_source.selectedOptions[0].text.split(" (")[0].toLowerCase());
    if (form.answer_mode.value === "typed") changed.push("type the name");
    if (form.answer_mode.value === "photos") changed.push("pick the photo");
    if (!form.hide_dead.checked) changed.push("dead organisms shown");
    if (!form.introduce_new.checked) changed.push("no meeting new species");
    if (form.scientific_names.checked) changed.push("scientific names only");
    if (form.source_type.value !== "list" && !form.skip_introduced.checked) changed.push("introduced species kept");
    document.getElementById("options-summary").textContent =
      `· ${form.new_per_day.value || 0} new a day` + (form.answer_mode.value === "typed" ? ""
        : ` · ${form.num_choices.value} ${form.answer_mode.value === "photos" ? "photos" : "choices"}`) + (changed.length ? ` · ${changed.join(" · ")}` : "");
  }
  form.querySelector("#more-options").addEventListener("input", showSummary);
  form.querySelector("#more-options").addEventListener("change", showSummary);
  showSummary();

  const countNames = () => {
    const n = form.species.value.split("\n").map((x) => x.trim()).filter(Boolean).length;
    document.getElementById("name-count").textContent = n
      ? `${n} names. Looking them up takes about ${n > 60 ? Math.ceil(n / 60) + " min" : n + " s"} in the background (cards appear as they're found).`
      : "";
  };
  form.species.addEventListener("input", countNames);
  document.getElementById("species-file").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const text = await readTextFile(file);
    form.species.value = (form.species.value.trim() ? form.species.value.trim() + "\n" : "") + text.trim();
    if (!form.name.value) form.name.value = file.name.replace(/\.[^.]+$/, "");
    countNames();
  });

  autocomplete(document.getElementById("taxon-q"), document.getElementById("taxon-results"),
    (q) => api.get(`/api/search/taxa?q=${encodeURIComponent(q)}`),
    (t) => `${t.photo_url ? `<img src="${esc(t.photo_url)}" alt="">` : ""}${taxonLabel(t)} <span class="muted">${esc(t.rank)}</span>`,
    (t) => {
      document.getElementById("taxon-q").value = "";
      if (taxa.some((x) => x.id === t.id)) return;
      taxa.push(t);
      showTaxa();
      nameAfterGroups();
    });

  autocomplete(document.getElementById("place-q"), document.getElementById("place-results"),
    (q) => api.get(`/api/search/places?q=${encodeURIComponent(q)}`),
    (p) => esc(p.name),
    (p) => {
      place = p;
      document.getElementById("place-q").value = "";
      document.getElementById("place-picked").innerHTML = `Chosen: ${esc(p.name)} <a href="#" id="clear-place">clear</a>`;
      document.getElementById("clear-place").onclick = (e) => { e.preventDefault(); place = null; document.getElementById("place-picked").innerHTML = ""; };
    });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const type = form.source_type.value;
    const body = {
      name: form.name.value,
      source_type: type,
      limit: +form.limit.value,
      num_choices: +form.num_choices.value,
      new_per_day: +form.new_per_day.value,
      hide_dead: form.hide_dead.checked,
      introduce_new: form.introduce_new.checked,
      scientific_names: form.scientific_names.checked,
      answer_mode: form.answer_mode.value,
      photo_choice: form.photo_choice.value,
      answer_source: form.answer_source.value,
      new_order: form.new_order.value,
    };
    if (type !== "list") { body.skip_introduced = form.skip_introduced.checked; }
    if (type === "list") body.species = form.species.value.split("\n").map((s) => s.trim()).filter(Boolean);
    if (taxa.length && type !== "list") {
      body.taxon_id = taxa[0].id;
      if (taxa.length > 1) body.taxon_ids = taxa.map((t) => t.id);
      body.taxon_name = taxa.map((t) => t.common_name || t.name).join(" and ");
    }
    if (place) { body.place_id = place.id; body.place_name = place.name; }
    if (type === "taxon" && !taxa.length) return toast("Pick a group first.", true);
    if (type === "place" && !place) return toast("Pick a place first.", true);
    if (type === "list" && !body.species.length) return toast("Add at least one species.", true);

    const status = document.getElementById("form-status");
    const btn = form.querySelector("button[type=submit]");
    btn.disabled = true;
    status.textContent = "Creating deck…";
    try {
      const deck = await api.post("/api/decks", body);
      location.hash = `#/deck/${deck.id}`;   // the deck page shows progress while species are found
    } catch (err) {
      toast(err.message, true);
      status.textContent = "";
    } finally { btn.disabled = false; }
  });
}
