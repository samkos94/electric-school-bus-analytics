English | [Français](README.fr.md)

# Electric school buses in the US

Work from my Master's in Business Intelligence & Analytics at EFREI Paris. All of it uses the [WRI dataset on electric school bus adoption](https://datasets.wri.org/dataset/electric_school_bus_adoption), which lists US school districts and whether they have committed to electric buses.

The question behind it: which districts are likely to switch to electric buses, and which ones should be targeted next?

## What's in the repo

- `notebooks/TP1_RandomForest_ESB_resultats.ipynb`: predicting adoption with a Random Forest
- `notebooks/TP2_KMeans_ESB.ipynb`: grouping districts with K-means
- `notebooks/TP3_Hierarchical_ESB.ipynb`: hierarchical clustering, compared with K-means
- `dashboard/app.py`: a Streamlit KPI dashboard made for my Data-Driven Decision Making course

## Random Forest

Only about 11% of districts have electric buses. The first model had 90% accuracy but only found 12% of the adopters, so accuracy wasn't the right metric here. After tuning (a loop over the number of trees and depth, then `GridSearchCV` with balanced class weights), the F1 score on adopters went from 0.21 to 0.38 and recall from 12% to 43%.

The most useful features were the size of the district, the share of non-white students, PM2.5 pollution and the share of students eligible for free lunch. At the end I used the model to list districts that look like adopters but don't have electric buses yet.

<img src="images/rf_confusion_matrix.png" width="45%"> <img src="images/rf_feature_importance.png" width="50%">

## K-means

I grouped about 9,300 districts using socio-economic and environmental variables (income, poverty, free lunch, air pollution, asthma rate…). With the elbow method, the silhouette score and Davies-Bouldin, I kept 3 clusters. The adoption rate goes from about 7% in one group to 17% in another.

<img src="images/kmeans_cluster_profiles.png" width="55%"> <img src="images/kmeans_adoption_by_cluster.png" width="40%">

## Hierarchical clustering

Same data, this time with a dendrogram. I compared several linkage methods and distances, kept Ward with 3 clusters and compared the result with K-means (silhouette, Davies-Bouldin, adjusted Rand index and a PCA plot).

<img src="images/hierarchical_dendrogram.png" width="45%"> <img src="images/kmeans_vs_hierarchical_pca.png" width="50%">

## Dashboard

Four tabs: an overview (buses by adoption stage, electric vs diesel), a ranking, a view by state and a data export, with filters on the side.

```bash
pip install -r requirements.txt
cd dashboard
streamlit run app.py
```

To run the notebooks, download the dataset from WRI and put the `electric_school_bus_adoption_dataset_v10_2026-06jun` folder in `notebooks/`.

Built with Python, pandas, scikit-learn, SciPy, Matplotlib, Streamlit and Plotly.
