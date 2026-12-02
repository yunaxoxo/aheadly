//! History-indexed target predictor. **Yours to implement.**
//!
//! "Which tool call comes next?" is the problem a CPU's *indirect* branch
//! predictor solves ("where does this jump go?"), not the taken/not-taken
//! problem of a conditional branch. So the design is a small family of
//! tagged tables, one per history length, each mapping a hash of the recent
//! call history to a previously seen target with a confidence counter: a
//! cut-down ITTAGE.
//!
//! A *target* is an opaque `u64` (the Python side hashes a canonical tool
//! call into one). A *history* is the targets of the most recent calls,
//! oldest first.
//!
//! Acceptance tests: `tests/test_predictor.py`.

// TODO(you): delete once every stub here is implemented.
#![allow(unused_variables, dead_code)]

/// An opaque id for one canonical tool call.
pub type Target = u64;

/// Table geometry. Validated by [`Config::new`].
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Config {
    /// History length of each table, strictly increasing. `0` is a base table
    /// indexed by nothing (it predicts the globally most frequent follower).
    pub history_lengths: Vec<usize>,
    /// Each table has `2^table_bits` entries.
    pub table_bits: u32,
    /// Bits of tag stored per entry to detect aliasing.
    pub tag_bits: u32,
    /// Saturating confidence counter ceiling.
    pub max_confidence: u8,
}

impl Config {
    /// Validate a geometry. `lib.rs` maps the `Err` to a Python `ValueError`.
    pub fn new(
        history_lengths: Vec<usize>,
        table_bits: u32,
        tag_bits: u32,
        max_confidence: u8,
    ) -> Result<Self, String> {
        if history_lengths.is_empty() {
            return Err("history_lengths must not be empty".into());
        }
        if history_lengths.windows(2).any(|w| w[0] >= w[1]) {
            return Err("history_lengths must be strictly increasing".into());
        }
        if !(1..=20).contains(&table_bits) {
            return Err("table_bits must be between 1 and 20".into());
        }
        if !(1..=32).contains(&tag_bits) {
            return Err("tag_bits must be between 1 and 32".into());
        }
        if max_confidence == 0 {
            return Err("max_confidence must be at least 1".into());
        }
        Ok(Self {
            history_lengths,
            table_bits,
            tag_bits,
            max_confidence,
        })
    }

    /// The longest history any table looks at.
    pub fn max_history(&self) -> usize {
        *self.history_lengths.last().expect("validated non-empty")
    }
}

/// One prediction: a target and the confidence of the entry that proposed it.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Candidate {
    pub target: Target,
    pub confidence: u8,
}

/// The predictor's state. You choose the fields.
#[derive(Debug, Clone)]
pub struct Predictor {
    config: Config,
    // TODO(you): the tables. What does one entry hold?
}

impl Predictor {
    /// An empty predictor: predicts nothing until it has been updated.
    pub fn new(config: Config) -> Self {
        todo!("predictor::Predictor::new")
    }

    /// Up to `k` distinct candidates for the call that follows `history`, most
    /// confident first; ties broken in favour of the longer history.
    ///
    /// Contract: pure (no state change); never returns a target twice; never
    /// more than `k`; an empty history is valid (only the length-0 table applies).
    /// Only the last `config.max_history()` targets of `history` matter.
    ///
    /// Hints: which table should win when two tables both have a matching
    /// entry, and why? What exactly goes into the hash and the tag, so that
    /// histories `[A, B]` and `[B, A]` do not collide by construction?
    pub fn predict(&self, history: &[Target], k: usize) -> Vec<Candidate> {
        todo!("predictor::Predictor::predict")
    }

    /// Learn that `actual` followed `history`.
    ///
    /// Contract: after enough repetitions of a deterministic pattern, the
    /// pattern's next call is the first candidate. A wrong entry loses
    /// confidence before it is replaced, so one surprise does not erase a
    /// well-established pattern.
    ///
    /// Hints: on a correct prediction, which entries do you strengthen? On a
    /// miss, where do you allocate a new entry: every longer table, one of
    /// them, or none? What makes an entry eligible for replacement?
    pub fn update(&mut self, history: &[Target], actual: Target) {
        todo!("predictor::Predictor::update")
    }
}
