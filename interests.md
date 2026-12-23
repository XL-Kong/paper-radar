# Research interests

This file is the human-readable profile. Each `## ` section is a **topic**: its
text is embedded and used as a seed vector for ranking, and Claude reads the whole
file when choosing and summarizing papers. The weekly job proposes edits as a PR.

## Time-series tokenization and foundation models
Tokenization and pretraining for multivariate time series: patch, quantized and
learnable tokenizers, time-series foundation models such as Chronos, TimesFM,
Moirai, MOMENT and Panda, irregularly sampled, asynchronous and multi-rate
sensor channels, missing channels, inter-channel delays and alignment,
continuous-time and state space models, neural ODE and CDE, Mamba, delay
embedding, phase-space reconstruction and Takens' theorem, Koopman operators,
dynamical-systems views of what a token should encode, and evaluation beyond
forecasting: classification, event detection and cross-channel reconstruction.

## Physiological signals and sleep
Machine learning on ECG, PPG, arterial and finger blood pressure, respiration
and polysomnography: biosignal foundation models such as ECG-FM, PaPaGei and
SleepFM, masked and contrastive pretraining for wearables, sleep staging, sleep
apnea and respiratory event detection on SHHS, MESA and PhysioNet CinC 2018,
SpO2 and airflow, cuffless blood pressure, pulse arrival time, signal quality
assessment, artifact detection, channel synchronization, subject-independent
evaluation, cross-dataset generalization and fusion of cardiac and respiratory
channels.

## Contactless vital-sign sensing with radar
FMCW and millimetre-wave radar for heartbeat and respiration: separating
cardiac micro-motion from respiration harmonics and body movement, inter-beat
intervals and heart rate variability from radar, chest-wall displacement and
scattering models, phase demodulation, subspace and decomposition methods such
as singular spectrum analysis, VMD and EMD, deep learning that reconstructs ECG
or heart sounds from radar, overnight and sleep monitoring validated against
ECG or polysomnography, multi-person sensing, and related UWB and Wi-Fi CSI
vital-sign work.

## Astronomy foundation models and stellar spectra
Foundation and multimodal models for astronomy: Gaia XP and RVS spectra, LAMOST,
APOGEE, DESI and SDSS spectra, cross-survey spectrum translation and shared
representations, AION-1, SpecCLIP, AstroCLIP and AstroM3, contrastive and masked
pretraining, tokenizers for spectra, stellar parameters and abundances (Teff,
log g, [Fe/H], alpha), heteroscedastic measurement uncertainty, extinction and
dust, light curves and variability from ZTF, TESS and Rubin LSST, and fusion of
spectra, light curves and photometry.

## Cognitive load and physiological computing
Inferring mental workload, cognitive load and stress from physiology: ECG and
heart rate variability, blood pressure, respiration, electrodermal activity,
pupil and EEG, in the lab and with wearables. Study design and ground truth
with n-back, reading and dual tasks, NASA-TLX and subjective ratings against
task level, person-specific calibration, few-shot personalization, confounds
from speech, motion and posture, in-the-wild validation, datasets such as WESAD
and CLARE, and pre-registration and reproducibility in ubiquitous computing and
HCI (IMWUT, UbiComp, CHI).

## Representation learning and world models
Self-supervised representation learning: joint-embedding predictive
architectures (I-JEPA, V-JEPA), world models with latent or implicit dynamics,
hierarchical planning in latent space, predictive against contrastive and
masked objectives, CLIP-style multimodal alignment and its alternatives,
missing-modality learning, shared and modality-private latents, identifiability
of the underlying state, linear probing, representation collapse and how
representations change with scale.

## AI agents for science
LLM agents and AI co-scientists for scientific discovery and data analysis:
autonomous experiment loops, agents that run machine learning research,
data-analysis agents for scientific, sensor and time-series data, language
models that reason over numeric signals, tables and plots, tool use and code
execution for science, benchmarks and reliability of agent-produced results,
retrieval over scientific literature, and foundation models for scientific
domains (AI for science).

## Preferences
- Prefer top ML venues (NeurIPS, ICML, ICLR), IMWUT/UbiComp and CHI, IEEE
  journals for sensing (TMTT, JBHI, TBME, TIM) and top astronomy journals
  (ApJ, MNRAS, A&A, AJ).
- Prefer papers with new methods, released code or data, or reusable insights
  over pure application papers.
- Skip forecasting-leaderboard papers with no new idea, automotive and
  communications radar with no vital signs, and LLM application papers with no
  evaluation.
