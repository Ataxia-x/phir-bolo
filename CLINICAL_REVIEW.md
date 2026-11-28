# Checking Phir Bolo against current speech-therapy practice

This file compares each part of the app with published therapy approaches and age norms. It also lists what was changed because of this review. The app supports therapy prescribed by a speech-language pathologist (SLP). It does not diagnose.

## How each part of the app lines up with published practice

| Area | What practice says | What Phir Bolo does | Changed in this review? |
|---|---|---|---|
| **Help for word-finding (cueing)** | ASHA lists word-retrieval cueing with **semantic cues** (meaning or context) and **phonological cues** (first sound). Studies of increasing versus decreasing cue order found **similar results**. More help early (high-cue or *errorless* practice) gave bigger gains in people with more severe aphasia, who also preferred it. | Picture first, then a **meaning hint**, then the **first sound** ("paa…"), then the whole word. Therapists can choose **"most help first (errorless)"** in Settings. | ✅ Added an errorless option and meaning hints |
| **Semantic Feature Analysis (SFA)** | Guided questions about a word's use, location and category strengthen word retrieval. | Each word can have a short **meaning hint** ("You drink it when you are thirsty"). The therapist can type or dictate it, or Gemini can write it in the patient's language without saying the word itself. The hint plays before the first-sound cue. | ✅ Added (a simplified, single-hint version of SFA) |
| **Melodic Intonation Therapy (MIT)** | For severe non-fluent aphasia with good comprehension. Phrases are sung on **two pitches**, with **hand tapping on each syllable**, and the singing is faded over time. | **Sing it**: a two-note hummed tune, one note per syllable. The syllables light up with each beat and a ✋ prompt asks the patient to tap. The model then says the phrase slowly. The app scores the **pitch range** and the words. | ✅ Added syllable beats and the tap prompt |
| **Personally relevant practice** | ASHA calls for personally salient, culturally responsive materials. Home programmes and care-partner "treatment extenders" help carry-over. | Families add words like *chai*, *Rahul* or *Bhagwan* **by voice**, with photos and **their own voice as the model**. The caregiver has a defined role. The app works in 11 Indian languages. | Already in place |
| **Language of treatment** | Treat in the language(s) the person uses. Consider generalisation across languages. | 11 languages for the UI, prompts and speech recognition. Roman, native-script and mixed answers are all accepted. Therapists can add accepted alternative pronunciations. | Already in place |
| **Measuring generalisation (probes)** | Therapy studies check both **treated and untreated words** without feedback, to see whether gains carry over. | **Weekly word check**: every word once, no hints, neutral feedback. The results appear in the progress screen and the report. | ✅ Added |
| **Endurance and fatigue** | ASHA lists *endurance* as a co-factor and suggests **splitting sessions** if needed. | Mood check before each session. A tired day gives a shorter session (3 words). During the session the app watches for **tiredness signs** (softer voice, slower speech, longer delay before speaking, falling scores) and offers a kind stop. | ✅ Added |
| **Home practice dose** | Self-managed computer therapy at home (for example the Big CACTUS trial in the UK) improved word finding for **practised, personally chosen words** with regular daily use. Conversation gains were smaller. | Daily reminder (in the app and on WhatsApp). Practised words are tracked over time. Phrases and scripts are included to support use in daily life. | Already in place. Conversation practice is a future step |
| **Breath support and loudness** | Maximum phonation time (MPT) norms: about **14–15 s for healthy adults over 65**, and 20–30 s for younger adults. | **Loud voice** exercise: hold "aaa". The app measures seconds held and loudness against a goal the therapist sets (default 6 s). The age norm is shown to the caregiver and therapist. | ✅ Norms shown |
| **Speech-muscle speed and evenness (diadochokinesis, DDK)** | Pa-ta-ka norms for healthy adults over 65 are roughly **3–8 syllables per second**. It is a standard dysarthria task. | **Pa-ta-ka** exercise: the app counts the syllable beats, the rate per second and how even they are. The age norm is shown. | ✅ Norms shown |
| **Over-learned (automatic) speech** | Counting and other sequences are often easier than single words, and build confidence. | **Counting** exercise from 1 to 5. Digit answers like "1 2 3" are accepted. | Already in place |
| **How understandable speech is (intelligibility)** | The gold standard is **listener-based**: how much an unfamiliar listener understands. | Several "listeners": the recogniser (verbatim mode), Gemini listening to the audio, a check of the sound against a model voice that needs no transcript, and the caregiver's verdict. The **therapist hears the real recordings**: first, middle and latest. | Improved with the sound-level scoring |
| **Feedback** | Encouraging, never shaming. Patients may stop if they feel judged unfairly. | Never says "wrong". Never mentions a broken streak. The app judges each try itself and never asks the patient to rate their own speech; genuinely unclear tries go to the therapist for a verdict. | Improved |
| **Standardised assessment** | Formal tests (for example WAB-R and Indian-language adaptations) stay with the SLP. | The app produces a *possible profile* only as a hypothesis for the therapist. It does not diagnose. | Already in place. A future step is to import the SLP's baseline scores |

## Gaps that are still open (good next steps)

1. **Check the app against therapists' ratings.** Ask 2–3 SLPs to rate 50 or more recordings, and measure how often they agree with the app. This is the key pilot metric.
2. **Full SFA and Phonological Components Analysis (PCA).** Turn the single hint into the full sets of questions: category, use, action, properties, location and association for SFA; rhyme, first sound, last sound and syllable count for PCA.
3. **Conversation and script practice.** Use the patient's own short dialogues, such as ordering chai or calling Rahul, for carry-over into daily life.
4. **Rate and rhythm pacing for apraxia of speech.** Use a metronome, plus feedback on practice spread across days.
5. **Pre-recorded spoken instructions** in each language, for patients who can't read.
6. **Clinical governance.** Get ethics approval for the pilot, follow India's DPDP Act 2023 for consent and data storage, and give the therapist a dashboard to approve plans.

## Sources
- ASHA Practice Portal, Aphasia (treatment approaches, principles, co-factors such as endurance): https://www.asha.org/practice-portal/clinical-topics/aphasia
- High-cue versus low-cue (errorless versus errorful) learning in aphasia, and cue-hierarchy comparisons: https://pmc.ncbi.nlm.nih.gov/articles/PMC4105211
- Meta-analysis of confrontation naming treatments (ASHA Evidence Maps): https://apps.asha.org/EvidenceMaps/Articles/ArticleSummary/08bca9a6-f272-f011-815b-005056834e2b
- Systematic review of Semantic Feature Analysis: https://openaccess.city.ac.uk/id/eprint/19317/1/A%20Systematic%20Review%20of%20Semantic%20Feature%20Analysis%20Therapy%20Studies%20for%20Aphasia.pdf
- Melodic Intonation Therapy (two pitches, hand tapping): https://pmc.ncbi.nlm.nih.gov/articles/PMC2780359
- Self-managed computerised therapy at home (Big CACTUS and adherence): https://pmc.ncbi.nlm.nih.gov/articles/PMC9350823 and https://eprints.whiterose.ac.uk/168287/1/Harrison%202020%20Adherence%20to%20Computer%20Aphasia%20Therapy.pdf
- Treated versus untreated probes and generalisation: https://pubs.asha.org/doi/10.1044/2018_JSLHR-L-16-0102
- Voice and motor-speech norms (MPT, DDK): https://theadultspeechtherapyworkbook.com/norms-for-voice/

*Notes:* MPT and DDK figures are for healthy older adults. They are reference points, not goals for stroke survivors. The SLP sets each person's goals. Two sources (the MIT and Big CACTUS papers on PubMed Central) were blocked by a browser check when I tried to open them. For those two, the summary above comes from the search results and from what is widely documented about these approaches.
