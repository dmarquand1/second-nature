// Build questions and check answers, like app/quiz.py.
// Photos load straight from iNaturalist (nothing is copied or re-hosted).
IQ.quiz = (() => {
  const S = IQ.store, U = IQ.util, cfg = IQ.config, T = IQ.taxa, F = IQ.fsrs, Sch = IQ.scheduler;

  function licenceInfo(code) {
    if (!code) return { license_name: "All rights reserved", license_url: null };
    code = code.toLowerCase();
    if (code === "cc0") return { license_name: "CC0", license_url: "https://creativecommons.org/publicdomain/zero/1.0/" };
    if (code.startsWith("cc-")) {
      const parts = code.slice(3);
      return { license_name: "CC " + parts.toUpperCase(), license_url: `https://creativecommons.org/licenses/${parts}/4.0/` };
    }
    return { license_name: code, license_url: null };
  }

  function photoUrl(url, size = "large") {
    for (const s of ["square", "small", "medium", "large", "thumb", "original"]) url = url.split(`/${s}.`).join(`/${size}.`);
    return url;
  }
  const photoSizes = (url) => ({ url: photoUrl(url, "medium"), large: photoUrl(url, "large"), original: photoUrl(url, "original") });

  const isOpen = (code) => cfg.OPEN_LICENCES.includes((code || "").toLowerCase());
  // The photos of an observation we're allowed to show with the current setting.
  const usablePhotos = (obs) => (obs.photos || []).filter((p) => !IQ.settings.openLicenceOnly() || isOpen(p.license));

  // True if the community annotated this observation "Alive or Dead: Dead".
  const isDead = (o) => (o.annotations || []).some((a) =>
    a.controlled_attribute_id === cfg.ALIVE_OR_DEAD_TERM && a.controlled_value_id === cfg.DEAD_VALUE);

  async function storeObservations(taxonId, results, poolPlaceId) {
    const recs = [];
    for (const o of results.slice(0, cfg.OBSERVATIONS_PER_TAXON)) {
      const photos = (o.photos || []).filter((p) => p.url).slice(0, cfg.PHOTOS_KEPT_PER_OBSERVATION)
        .map((p) => ({ url: photoUrl(p.url), attribution: p.attribution ?? null, license: p.license_code ?? null }));
      if (!photos.length) continue;
      let lat = null, lng = null;
      if (o.location) {
        const [a, b] = String(o.location).split(",").map(Number);
        if (!Number.isNaN(a) && !Number.isNaN(b)) { lat = a; lng = b; }
      }
      const old = S.get("observations", o.id);
      recs.push({
        id: o.id, taxon_id: taxonId, photos, latitude: lat, longitude: lng,
        obscured: o.obscured ? 1 : 0, positional_accuracy: o.positional_accuracy ?? null, place_guess: o.place_guess ?? null,
        observed_on: o.observed_on ?? null, observer: (o.user || {}).login ?? null,
        pool_place_id: poolPlaceId ?? old?.pool_place_id ?? null, dead: isDead(o) ? 1 : 0,
        faves: Number(o.faves_count) || 0,
        times_shown: old?.times_shown ?? 0, last_shown: old?.last_shown ?? null, retired: 0,
      });
    }
    await S.putMany("observations", recs);
  }

  // Retired observations (pools fetched most-favourited first, before 0.6.3) are kept only
  // for old questions: they're never shown again, and a fresh pool is fetched instead.
  const storedFor = (taxonId) => S.where("observations", (r) => r.taxon_id === taxonId && !r.retired && usablePhotos(r).length > 0);
  async function retireFavouritePoolsOnce() {
    const KEY = "sn.pools063";
    try { if (localStorage.getItem(KEY) === "1") return; } catch { return; }
    const old = S.all("observations").filter((r) => !r.retired).map((r) => ({ ...r, retired: 1 }));
    if (old.length) await S.putMany("observations", old);
    try { localStorage.setItem(KEY, "1"); } catch {}
  }

  // Observations to quiz on for this species, fetching from iNat if needed.
  // Prefers the deck's place; falls back to worldwide if it has too few.
  async function observationPool(taxonId, placeId, o = {}) {
    let rows = storedFor(taxonId);
    // Photos saved before version 0.4.1 don't say whether the organism is dead yet:
    // look them up again once (usually straight from the cache).
    const unchecked = new Set(rows.filter((r) => r.dead == null || r.faves == null).map((r) => r.pool_place_id ?? null));
    for (const pid of unchecked) {
      await storeObservations(taxonId, await IQ.inat.observations(taxonId, pid, cfg.OBSERVATIONS_PER_TAXON, o), pid);
    }
    if (unchecked.size) {
      const left = S.where("observations", (r) => r.taxon_id === taxonId && !r.retired && (r.dead == null || r.faves == null))
        .map((r) => ({ ...r, dead: r.dead ?? 0, faves: r.faves ?? 0 }));
      await S.putMany("observations", left);
      rows = storedFor(taxonId);
    }
    let local = rows.filter((r) => placeId && r.pool_place_id === placeId);
    let fetched = false;
    if (placeId && !local.length) {
      const results = await IQ.inat.observations(taxonId, placeId, cfg.OBSERVATIONS_PER_TAXON, o);
      if (results.length >= 3) { await storeObservations(taxonId, results, placeId); fetched = true; }
    }
    if (!rows.length && !fetched) {
      await storeObservations(taxonId, await IQ.inat.observations(taxonId, null, cfg.OBSERVATIONS_PER_TAXON, o), null);
      fetched = true;
    }
    if (fetched) { rows = storedFor(taxonId); local = rows.filter((r) => placeId && r.pool_place_id === placeId); }
    return local.length ? local : rows;
  }

  // Photo pools for many species with one request per 10 species.
  async function fillPoolsBatched(taxonIds, placeId, group = 10, minEach = 5, o = {}) {
    const have = new Set(S.where("observations", (r) => !r.retired && (r.pool_place_id ?? null) === (placeId ?? null)).map((r) => r.taxon_id));
    const todo = U.unique(taxonIds).filter((t) => !have.has(t));
    let filled = 0;
    for (let i = 0; i < todo.length; i += group) {
      const chunk = todo.slice(i, i + group);
      const results = await IQ.inat.observationsMany(chunk, placeId, 200, o);
      const by = new Map(chunk.map((t) => [t, []]));
      for (const ob of results) {
        const tx = ob.taxon || {};
        for (const sid of [tx.id, ...(tx.ancestor_ids || [])]) if (by.has(sid)) { by.get(sid).push(ob); break; }
      }
      for (const [sid, obs] of by) if (obs.length >= minEach) { await storeObservations(sid, obs, placeId); filled++; }
    }
    return filled;
  }

  // Least shown first. Ties in a fixed shuffled order (so warm-up can prepare the next photo),
  // tilted by favourites, same as app/quiz.py _obs_order:
  //   best - most favourites first; mixed - favourites likelier first; any - ignored.
  function obsKey(r, choice) {
    const shuffle = Number((BigInt(r.id) * 2654435761n) % 4294967296n) / 4294967296;
    const faves = r.faves || 0;
    if (choice === "best") return [r.times_shown || 0, -faves, shuffle];
    if (choice === "mixed") return [r.times_shown || 0, shuffle / (1 + Math.log1p(faves))];
    return [r.times_shown || 0, shuffle];
  }
  const less = (a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] < b[i]; return false; };
  function minObs(rows, choice = "any") {
    let best = null, bk = null;
    for (const r of rows) {
      const k = obsKey(r, choice);
      if (!best || less(k, bk)) { best = r; bk = k; }
    }
    return best;
  }
  // With hideDead, observations annotated as dead are skipped (unless that's all there is).
  async function nextObservation(taxonId, placeId, o = {}, hideDead = true, photoChoice = "any") {
    let c = await observationPool(taxonId, placeId, o);
    if (hideDead) { const alive = c.filter((r) => !r.dead); if (alive.length) c = alive; }
    return c.length ? minObs(c, photoChoice) : null;
  }

  // "Meet a new species" card, shown before its first question: a few photos (from other
  // observations than the question's), a short description, a link to iNaturalist, and
  // the species it's most often confused with (iNaturalist's "similar species", which
  // comes from real misidentifications), each with a photo. Everything comes from what
  // the question needed anyway or is cached, so it's ready as fast as the question.
  // Nothing here may stop the question: any part that fails is just left out.
  async function buildIntro(card, deck, quizObs, o = {}) {
    const t = S.get("taxa", card.taxon_id) || {};
    const intro = {
      taxon: { id: card.taxon_id, name: t.name, common_name: t.common_name ?? null,
               url: `https://www.inaturalist.org/taxa/${card.taxon_id}`,
               wikipedia_url: t.wikipedia_url ?? null, summary: t.summary ?? null,
               red_list: t.red_list ?? null },
      photos: [], lookalikes: [],
    };
    try {
      // Typical-looking photos, not the most favourited: people often favourite unusual
      // individuals (melanistic, leucistic, odd poses). So: the species' own iNaturalist
      // photo first (picked by the community to represent it), then observations in a fixed
      // shuffled order, leaving out the few most-favourited ones when there are plenty.
      const t0 = S.get("taxa", card.taxon_id) || {};
      const own = T.photoFor(t0);
      if (own && t0.photo_attribution) {
        intro.photos.push({ ...photoSizes(own), attribution: t0.photo_attribution, ...licenceInfo(t0.photo_license) });
      }
      let pool = (await observationPool(card.taxon_id, deck.place_id, o)).filter((r) => r.id !== quizObs.id && !r.dead);
      if (pool.length >= 8) {
        const top = new Set([...pool].sort((a, b) => (b.faves || 0) - (a.faves || 0)).slice(0, 3).map((r) => r.id));
        pool = pool.filter((r) => !top.has(r.id));
      }
      const mix = (r) => Number((BigInt(r.id) * 2654435761n) % 4294967296n);
      pool.sort((a, b) => mix(a) - mix(b));
      for (const r of pool) {
        if (intro.photos.length >= cfg.INTRO_PHOTOS) break;
        const p = usablePhotos(r)[0];
        if (p && !intro.photos.some((x) => x.url === photoSizes(p.url).url)) {
          intro.photos.push({ ...photoSizes(p.url), attribution: p.attribution, ...licenceInfo(p.license) });
        }
      }
    } catch (e) { if (e.status !== 502) console.warn(e); }
    try {
      const similar = await IQ.inat.similarSpecies(card.taxon_id, deck.place_id, o);
      for (const r of similar) {
        if (!r.taxon || r.taxon.id === card.taxon_id) continue;
        // Photo and credit straight from the answer (saved species may predate credits).
        const dp = r.taxon.default_photo || {};
        const photo = dp.medium_url || dp.square_url || dp.url;
        if (!photo || (IQ.settings.openLicenceOnly() && !isOpen(dp.license_code))) continue;   // side by side needs a photo
        const rec = S.get("taxa", r.taxon.id) || await T.upsert(r.taxon);
        intro.lookalikes.push({ id: rec.id, name: rec.name, common_name: rec.common_name ?? r.taxon.preferred_common_name ?? null,
                                photo_url: photoUrl(photo, "medium"), attribution: dp.attribution ?? null,
                                ...licenceInfo(dp.license_code), url: `https://www.inaturalist.org/taxa/${rec.id}` });
        if (intro.lookalikes.length >= cfg.INTRO_LOOKALIKES) break;
      }
    } catch (e) { if (e.status !== 502) console.warn(e); }
    return intro;
  }

  // A species as an answer option, with its typical photo (for "compare after a mix-up").
  // A species as an answer option, with a typical photo of it (for "compare after a mix-up").
  // Its iNaturalist default photo if we may show it; if that one isn't openly licensed (the
  // European Robin's is "all rights reserved", for one), the best photo of it we've already
  // saved, preferably not the question's own (0.15.1: before, the comparison said "No photo").
  function choiceOf(t, avoidObsId = null) {
    const p = T.photoFor(t);
    if (p) return { id: t.id, name: t.name, common_name: t.common_name ?? null,
                    photo: { url: photoSizes(p).url, attribution: t.photo_attribution ?? null, ...licenceInfo(t.photo_license) } };
    const saved = storedFor(t.id).filter((o) => !o.dead)
      .sort((a, b) => (a.id === avoidObsId) - (b.id === avoidObsId) || (b.faves || 0) - (a.faves || 0) || a.id - b.id)[0];
    const sp = saved && usablePhotos(saved)[0];
    return { id: t.id, name: t.name, common_name: t.common_name ?? null,
             photo: sp ? { url: photoSizes(sp.url).url, attribution: sp.attribution ?? null, ...licenceInfo(sp.license) } : null };
  }

  // Pick the photo (0.17.0): the question's own photo plus one photo of each lookalike, from
  // a real observation like the question's (never the species' polished iNaturalist photo,
  // which would stand out). Same rules as the question's photo: the deck's place first,
  // dead ones left out, least shown first. Lookalikes with no photo we can use are skipped
  // (pick() gave a couple of spares). Shuffled. Each tile: the species and its photo.
  function photoTile(t, o) {
    const p = usablePhotos(o)[0];
    return { id: t.id, name: t.name, common_name: t.common_name ?? null,
             photo: { ...photoSizes(p.url), attribution: p.attribution ?? null, ...licenceInfo(p.license),
                      observation_id: o.id, place_guess: o.place_guess ?? null, observed_on: o.observed_on ?? null } };
  }
  async function photoTiles(targetId, obs, distractors, want, deck) {
    const tiles = [photoTile(S.get("taxa", targetId), obs)];
    for (const d of distractors) {
      if (tiles.length > want) break;
      let o = null;
      try { o = await nextObservation(d.id, deck.place_id, {}, deck.hide_dead !== false, deck.photo_choice || "any"); }
      catch (e) { if (e.status !== 502) throw e; }
      if (!o || !usablePhotos(o).length) continue;
      tiles.push(photoTile(S.get("taxa", d.id) || d, o));
      await S.update("observations", o.id, { times_shown: (o.times_shown || 0) + 1, last_shown: U.now() });
    }
    return U.shuffle(tiles);
  }

  async function nextQuestion(deckId, { practice = false } = {}) {
    const deck = S.get("decks", deckId);
    if (!deck) throw U.error("Deck not found.", 404);
    const have = S.where("cards", (c) => c.deck_id === deckId).length;
    if (!have) throw U.error("This deck has no species yet.");
    // Don't start on a deck that's still finding its species with only one or two in
    // (you'd see the same species over and over): wait for a few more.
    if (have < cfg.MIN_SPECIES_TO_STUDY &&
        S.where("jobs", (j) => j.deck_id === deckId && j.kind === "build" && ["queued", "running"].includes(j.status)).length) {
      throw U.error(`This deck is still finding its species (${have} so far).`);
    }
    let card = Sch.pickNextCard(deckId, { practice });
    let counts = Sch.queueCounts(deckId);
    // A species with no research-grade photos we can use is taken out of the deck
    // (the deck page lists them), and the next species is tried instead.
    let obs = null;
    for (let i = 0; i < cfg.MAX_NO_PHOTO_SKIPS && !obs; i++) {
      if (!card) return { done: true, counts };
      obs = await nextObservation(card.taxon_id, deck.place_id, {}, deck.hide_dead !== false, deck.photo_choice || "any");
      if (obs) break;
      await IQ.decks.dropNoPhotoSpecies(deckId, card.taxon_id);
      if (!S.where("cards", (c) => c.deck_id === deckId).length) {
        throw U.error("None of the species in this deck have research-grade photos we can show.");
      }
      card = Sch.pickNextCard(deckId, { practice });
      counts = Sch.queueCounts(deckId);
    }
    if (!obs) throw U.error("No research-grade photos found for these species on iNaturalist.");
    const typed = deck.answer_mode === "typed", photoMode = deck.answer_mode === "photos";
    let choiceIds = [], tiles = null;
    if (typed) {
      // Typed answers (0.12.0): no choices. Look up the species' family, genus etc. now, so
      // the ranks you got right can be shown at once after a wrong guess.
      try { await ancestorLadder(card.taxon_id); } catch (e) { if (e.status !== 502) console.warn(e); }
    } else {
      const want = deck.num_choices - 1;
      const distractors = await IQ.distractors.pick(card.taxon_id, photoMode ? want + cfg.PHOTO_SPARE_LOOKALIKES : want,
        { deckId, placeId: deck.place_id, lat: obs.latitude, lng: obs.longitude });
      if (photoMode) {
        tiles = await photoTiles(card.taxon_id, obs, distractors, want, deck);
        choiceIds = tiles.map((t) => t.id);
      } else choiceIds = U.shuffle([card.taxon_id, ...distractors.map((d) => d.id)]);
    }
    const intro = Sch.isFresh(card) && deck.introduce_new !== false ? await buildIntro(card, deck, obs) : null;
    const q = await S.insert("questions", { deck_id: deckId, card_id: card.id, observation_id: obs.id, choices: choiceIds,
                                           created_at: U.now(), answered: 0, ...(intro ? { introduced: 1 } : {}) });
    await S.update("observations", obs.id, { times_shown: (obs.times_shown || 0) + 1, last_shown: U.now() });
    // Each choice comes with a typical photo of it (its iNaturalist photo), so after a mix-up
    // your pick and the right answer can be compared side by side at once: the page
    // downloads these with the question.
    const choices = tiles || choiceIds.map((id) => choiceOf(S.get("taxa", id), obs.id));
    return {
      question_id: q.id, deck_id: deckId,
      // Photographer and licence go with each photo (shown under it), as the licences require.
      photos: usablePhotos(obs).slice(0, cfg.MAX_PHOTOS_PER_QUESTION)
        .map((p) => ({ ...photoSizes(p.url), attribution: p.attribution, ...licenceInfo(p.license) })),
      location: { lat: obs.latitude, lng: obs.longitude, obscured: !!obs.obscured, accuracy_m: obs.positional_accuracy,
                  place_guess: obs.place_guess },
      observed_on: obs.observed_on, choices, is_new: Sch.isFresh(card), counts,
      scientific_names: !!deck.scientific_names,   // show scientific names only (0.10.1)
      answer_mode: typed ? "typed" : photoMode ? "photos" : "choices",     // typed (0.12.0), pick the photo (0.17.0)
      guesses: typed ? cfg.TYPED_GUESSES : null,
      // Pick the photo: the species to find (its name is the question).
      ask: photoMode ? (({ name, common_name }) => ({ name, common_name: common_name ?? null }))(S.get("taxa", card.taxon_id)) : null,
      intro,
    };
  }

  function fmtSeconds(sec) {
    if (sec < 3600) return `${Math.max(1, IQ.util.pyRound(sec / 60))} min`;
    if (sec < 86400) return `${IQ.util.pyRound(sec / 3600)} h`;
    const days = sec / 86400;
    if (days < 31) { const d = IQ.util.pyRound(days); return `${d} day` + (d !== 1 ? "s" : ""); }
    if (days < 365) return `${(days / 30.4).toFixed(1)} months`;
    return `${(days / 365).toFixed(1)} years`;
  }

  function ratingPreviews(before, reviewedAt) {
    if (!before || before.stability === undefined) return {};   // old answers keep only the state
    const out = {};
    for (const r of [1, 2, 3, 4]) out[r] = fmtSeconds(Sch.schedule(before, r, reviewedAt).due - reviewedAt);
    return out;
  }

  // chosenTaxonId null: you gave up (typed answers). typed: a right answer is rated Good
  // whatever the time (typing takes longer than a click).
  async function answer(questionId, chosenTaxonId, responseMs = null, typed = false) {
    const q = S.get("questions", questionId);
    if (!q) throw U.error("Question not found.", 404);
    const card = S.get("cards", q.card_id);
    const obs = S.get("observations", q.observation_id);
    if (!card || !obs) throw U.error("Question not found.", 404);
    chosenTaxonId = chosenTaxonId == null ? null : Number(chosenTaxonId);
    const ans = S.get("taxa", card.taxon_id), chosen = chosenTaxonId == null ? null : S.get("taxa", chosenTaxonId);
    const observation = {
      id: obs.id, uri: `https://www.inaturalist.org/observations/${obs.id}`, observer: obs.observer, observed_on: obs.observed_on, place_guess: obs.place_guess,
      photos: usablePhotos(obs).slice(0, cfg.MAX_PHOTOS_PER_QUESTION).map((p) => ({ ...p, ...licenceInfo(p.license) })),
    };
    // A new species is asked before you meet it (0.9.5), then you meet it. A right answer
    // counts like any other (0.9.9). A wrong one doesn't count against you: no review, FSRS
    // untouched, and the species comes back for real a few minutes after you meet it.
    let review = S.where("reviews", (r) => r.question_id === questionId)[0];
    if (q.introduced) {
      if (!q.answered && card.state === F.NEW && card.met_at == null) await S.update("cards", card.id, { met_at: U.now() });
      if ((q.answered && !review) || (!q.answered && chosenTaxonId !== card.taxon_id)) {
        let pickBack = false;
        if (!q.answered) {
          await S.update("questions", questionId, { answered: 1, chosen_taxon_id: chosenTaxonId });
          pickBack = chosenTaxonId != null && await Sch.bringPickBack(q.deck_id, chosenTaxonId);
        }
        return { correct: false, rating: null, intervals: {}, warmup: true, meet: true, pick_back: pickBack,
                 answer: T.public(ans), chosen: chosen ? T.public(chosen) : null, observation };
      }
    }
    let pickBack = false;
    if (!q.answered || !review) {
      const correct = chosenTaxonId === card.taxon_id;
      // A mix-up: your pick comes back soon too (0.9.10).
      if (!correct && chosenTaxonId != null) pickBack = await Sch.bringPickBack(q.deck_id, chosenTaxonId);
      const rating = Sch.ratingFromAnswer(correct, typed ? null : responseMs);
      const [before] = await Sch.applyRating(card, rating);
      review = await S.insert("reviews", {
        question_id: questionId, deck_id: q.deck_id, card_id: card.id, taxon_id: card.taxon_id, observation_id: obs.id,
        chosen_taxon_id: chosenTaxonId, correct: correct ? 1 : 0, rating, response_ms: responseMs ?? null,
        reviewed_at: U.now(), card_before: before,
      });
      await S.update("questions", questionId, { answered: 1 });
    }
    return {
      correct: !!review.correct, rating: review.rating, intervals: ratingPreviews(review.card_before, review.reviewed_at),
      meet: !!q.introduced,      // a new species, right first time: meet it next (0.9.9)
      pick_back: pickBack,       // your wrong pick is a learned species here: back soon (0.9.10)
      answer: T.public(ans), chosen: chosen ? T.public(chosen) : null, observation,
    };
  }

  // ---- typed answers (0.12.0), like app/quiz.py -------------------------------------
  // You type the species' name (common or scientific) and pick it from the list. A wrong guess
  // fills in the "ladder": the ranks it shares with the right answer. cfg.TYPED_GUESSES goes;
  // only the first counts for spaced repetition (right: Good, wrong or giving up: Again), and
  // every wrong guess counts as a mix-up (IQ.util.wrongPicks).

  // Species matching what you've typed. sci: only scientific names match and are shown.
  // If iNaturalist can't be reached, species already saved in this browser are searched.
  async function searchSpecies(q, sci = false, limit = 8) {
    q = String(q || "").trim().replace(/\s+/g, " ");
    if (q.length < 2) return [];
    const words = q.toLowerCase().split(" ");
    const sciMatch = (name) => { const parts = String(name || "").toLowerCase().split(/\s+/);
      return words.every((w) => parts.some((p) => p.startsWith(w))); };
    let out;
    try {
      out = (await IQ.inat.autocompleteSpecies(q)).filter((t) => t.rank === "species")
        .map((t) => ({ id: t.id, name: t.name, common_name: t.preferred_common_name ?? null }));
    } catch (e) {
      if (e.status !== 502) throw e;
      const lq = q.toLowerCase();
      out = S.where("taxa", (t) => t.rank === "species" &&
        ((t.name || "").toLowerCase().includes(lq) || (t.common_name || "").toLowerCase().includes(lq)))
        .sort((a, b) => (b.obs_count || 0) - (a.obs_count || 0))
        .map((t) => ({ id: t.id, name: t.name, common_name: t.common_name ?? null }));
    }
    if (sci) out = out.filter((t) => sciMatch(t.name)).map((t) => ({ ...t, common_name: null }));
    return out.slice(0, limit);
  }

  // The species' kingdom, phylum, class, order, family and genus (those it has), top down.
  async function ancestorLadder(taxonId) {
    const t = await T.ensureDetails(taxonId);
    const anc = (t.ancestor_ids || []).filter((a) => a !== taxonId);
    const missing = anc.filter((a) => !(S.get("taxa", a) || {}).rank);
    if (missing.length) for (const a of await IQ.inat.taxaByIds(missing)) await T.upsert(a);
    const byRank = {};
    for (const a of anc) { const r = S.get("taxa", a); if (r && r.rank) byRank[r.rank] = r; }
    return cfg.LADDER_RANKS.filter((r) => byRank[r])
      .map((r) => ({ rank: r, id: byRank[r].id, name: byRank[r].name, common_name: byRank[r].common_name ?? null }));
  }

  // The ladder for one guess: names only for ranks it got right (or all, once revealed).
  async function ladder(answerId, guessId, reveal = false) {
    let rows = [];
    try { rows = await ancestorLadder(answerId); } catch (e) { if (e.status !== 502) throw e; }
    let shared = new Set();
    if (guessId != null) {
      const g = await T.ensureDetails(guessId);
      shared = new Set([...(g.ancestor_ids || []), guessId]);
    }
    const a = S.get("taxa", answerId) || { name: null };
    rows = rows.concat([{ rank: "species", id: answerId, name: a.name, common_name: a.common_name ?? null }]);
    return rows.map((r) => {
      const known = shared.has(r.id);
      return { rank: r.rank, known, ...(known || reveal ? { name: r.name, common_name: r.common_name } : {}) };
    });
  }

  // One typed guess (taxonId), or giving up (null). The answer stays hidden while you still
  // have goes; the final result also has everything answer() returns, plus "compare" photos.
  async function guess(questionId, taxonId, responseMs = null) {
    const q = S.get("questions", questionId);
    const card = q && S.get("cards", q.card_id);
    if (!q || !card) throw U.error("Question not found.", 404);
    const answerId = card.taxon_id;
    const state = q.guesses ? U.clone(q.guesses) : { ids: [], pick_back: false };
    const ids = state.ids;
    const isFinal = () => ids.length > 0 && (ids[ids.length - 1] === answerId || ids[ids.length - 1] == null ||
                                              ids.length >= cfg.TYPED_GUESSES);
    if (!isFinal()) {
      if (taxonId != null) { taxonId = Number(taxonId); await T.ensureDetails(taxonId); }
      ids.push(taxonId);
      if (ids.length === 1) {
        const first = await answer(questionId, taxonId, responseMs, true);
        state.pick_back = !!first.pick_back;
      } else if (taxonId != null && taxonId !== answerId) {
        const r = S.where("reviews", (x) => x.question_id === questionId)[0];   // a later wrong guess: a mix-up too
        if (r) await S.update("reviews", r.id, { more_picks: [...(r.more_picks || []), taxonId] });
      }
      await S.update("questions", questionId, { guesses: state });
    }
    const last = ids[ids.length - 1], final = isFinal();
    const g = last != null ? S.get("taxa", last) : null;
    const out = { final, right: last === answerId, guesses_left: Math.max(0, cfg.TYPED_GUESSES - ids.length),
                  guess: g ? T.public(g) : null,
                  ladder: last != null || final ? await ladder(answerId, last, final) : [] };
    if (!final) return out;
    const res = await answer(questionId, ids[0], null, true);    // already answered: just the reveal
    res.pick_back = state.pick_back;
    res.guesses = ids.map((t) => (t != null && S.get("taxa", t) ? T.public(S.get("taxa", t)) : null));
    const wrong = ids.find((t) => t != null && t !== answerId);
    res.compare = wrong != null && S.get("taxa", wrong)
      ? { right: choiceOf(S.get("taxa", answerId), q.observation_id), pick: choiceOf(S.get("taxa", wrong), q.observation_id) } : null;
    if (wrong != null && !res.chosen && S.get("taxa", wrong)) res.chosen = T.public(S.get("taxa", wrong));
    return { ...res, ...out };
  }

  async function rate(questionId, rating) {
    rating = Number(rating);
    if (![1, 2, 3, 4].includes(rating)) throw U.error("Rating must be 1 (Again), 2 (Hard), 3 (Good) or 4 (Easy).");
    const review = S.where("reviews", (r) => r.question_id === questionId)[0];
    if ((S.get("questions", questionId) || {}).introduced && !review) throw U.error("A wrong first answer to a new species has no rating.");
    if (!review) throw U.error("Answer the question first.");
    if (!review.correct && rating !== 1) throw U.error("A wrong answer is always rated Again.");
    if (S.where("reviews", (r) => r.card_id === review.card_id && r.id > review.id).length) {
      throw U.error("This species has been reviewed again since, so this rating can't change.");
    }
    const after = Sch.schedule(review.card_before, rating, review.reviewed_at);
    await Sch.saveState(review.card_id, after);
    await S.update("reviews", review.id, { rating });
    return { rating, due: after.due, state: after.state, previous_state: review.card_before.state };
  }

  return { isDead, obsKey, minObs, licenceInfo, photoUrl, photoSizes, usablePhotos, storeObservations, retireFavouritePoolsOnce, observationPool, fillPoolsBatched,
           nextObservation, nextQuestion, buildIntro, answer, rate, ratingPreviews, fmtSeconds,
           searchSpecies, ancestorLadder, ladder, guess };
})();
