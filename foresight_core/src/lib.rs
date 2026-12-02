//! # foresight_core: the native half of foresight
//!
//! Python imports this crate as `foresight._core`.
//!
//! | File           | Status                                         |
//! |----------------|------------------------------------------------|
//! | `lib.rs`       | **done**: the PyO3 surface                      |
//! | `predictor.rs` | **`todo!()`**: the history-indexed predictor    |
//!
//! Only this file touches Python; `predictor.rs` is plain Rust.
//!
//! ## Python-visible API (mirrored in `foresight/_core.pyi`)
//!
//! ```python
//! p = Predictor(history_lengths=[0, 1, 2, 4], table_bits=10, tag_bits=12, max_confidence=7)
//! p.predict(history: list[int], k: int) -> list[tuple[int, int]]   # (target, confidence)
//! p.update(history: list[int], actual: int) -> None
//! p.max_history -> int
//! ```

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

pub mod predictor;

use predictor::{Config, Target};

/// The predictor, owned by one proxy session. Not shared across threads.
#[pyclass(module = "foresight._core", name = "Predictor", unsendable)]
pub struct PyPredictor {
    inner: predictor::Predictor,
}

#[pymethods]
impl PyPredictor {
    #[new]
    #[pyo3(signature = (history_lengths = vec![0, 1, 2, 4], table_bits = 10, tag_bits = 12, max_confidence = 7))]
    fn new(
        history_lengths: Vec<usize>,
        table_bits: u32,
        tag_bits: u32,
        max_confidence: u8,
    ) -> PyResult<Self> {
        let config = Config::new(history_lengths, table_bits, tag_bits, max_confidence)
            .map_err(PyValueError::new_err)?;
        Ok(Self {
            inner: predictor::Predictor::new(config),
        })
    }

    /// Up to `k` (target, confidence) pairs, most confident first.
    fn predict(&self, history: Vec<Target>, k: usize) -> Vec<(Target, u8)> {
        self.inner
            .predict(&history, k)
            .into_iter()
            .map(|c| (c.target, c.confidence))
            .collect()
    }

    /// Learn that `actual` followed `history`.
    fn update(&mut self, history: Vec<Target>, actual: Target) {
        self.inner.update(&history, actual);
    }
}

#[pymodule]
fn _core(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<PyPredictor>()?;
    Ok(())
}
