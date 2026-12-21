# Weekly Progress Log

| Week | What we completed | Who did what | Problems and how we solved them | Plan for next week |
|---|---|---|---|---|
| 1 (to 8 Dec) | Data download, cleaning, EDA, baseline + 3 models, fresh-data set | Solo | fetch_data.py timed out; fixed retry/timeout and network | Django site: auth, predict form, DB |
| 2 (to 15 Dec) | Django project, accounts (login, register, roles), predictor models and ML module, validated prediction form, CSV batch prediction, history, admin | Solo | The ml folder was in the wrong place so makemigrations found no models; moved it into predictor/. GitHub push failed with a password error; fixed by signing in through the browser | Data Story page, model card, tests |
| 3 (to 22 Dec) | Data Story page with 7 charts and my interpretations, model card, live prediction, data card, tests, fresh-clone test | Solo | A fresh clone could not load the model (scikit-learn 1.9.1 vs 1.10.0), so I pinned package versions. Downloaded batch CSV had blank lines on Windows; fixed the line ending | Report, slides, notebooks, AI usage log |
