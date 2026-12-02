[English](README.md) | Français

# Les bus scolaires électriques aux États-Unis

Travaux réalisés pendant mon Master Business Intelligence & Analytics à l'EFREI Paris. Tout repose sur le [jeu de données du WRI sur l'adoption des bus scolaires électriques](https://datasets.wri.org/dataset/electric_school_bus_adoption), qui recense les districts scolaires américains et indique s'ils se sont engagés à passer à l'électrique.

La question de départ : quels districts vont probablement passer aux bus électriques, et lesquels faudrait-il cibler ensuite ?

## Contenu du dépôt

- `notebooks/TP1_RandomForest_ESB_resultats.ipynb` : prédire l'adoption avec un Random Forest
- `notebooks/TP2_KMeans_ESB.ipynb` : regrouper les districts avec K-means
- `notebooks/TP3_Hierarchical_ESB.ipynb` : clustering hiérarchique, comparé au K-means
- `dashboard/app.py` : un dashboard KPI Streamlit fait pour le cours Data-Driven Decision Making

## Random Forest

Seuls 11 % des districts environ ont des bus électriques. Le premier modèle avait 90 % d'accuracy mais ne trouvait que 12 % des adoptants : l'accuracy n'était pas la bonne mesure. Après réglage (boucle sur le nombre d'arbres et la profondeur, puis `GridSearchCV` avec des poids de classes équilibrés), le F1 sur les adoptants est passé de 0,21 à 0,38 et le rappel de 12 % à 43 %.

Les variables les plus utiles sont la taille du district, la part d'élèves non blancs, la pollution aux PM2.5 et la part d'élèves éligibles à la cantine gratuite. Pour finir, j'ai utilisé le modèle pour lister les districts qui ressemblent aux adoptants mais n'ont pas encore de bus électriques.

<img src="images/rf_confusion_matrix.png" width="45%"> <img src="images/rf_feature_importance.png" width="50%">

## K-means

J'ai regroupé environ 9 300 districts à partir de variables socio-économiques et environnementales (revenus, pauvreté, cantine gratuite, pollution, asthme…). Avec la méthode du coude, la silhouette et l'indice de Davies-Bouldin, j'ai gardé 3 clusters. Le taux d'adoption va d'environ 7 % dans un groupe à 17 % dans un autre.

<img src="images/kmeans_cluster_profiles.png" width="55%"> <img src="images/kmeans_adoption_by_cluster.png" width="40%">

## Clustering hiérarchique

Mêmes données, cette fois avec un dendrogramme. J'ai comparé plusieurs méthodes de liaison et distances, retenu Ward avec 3 clusters et comparé le résultat au K-means (silhouette, Davies-Bouldin, indice de Rand ajusté et projection ACP).

<img src="images/hierarchical_dendrogram.png" width="45%"> <img src="images/kmeans_vs_hierarchical_pca.png" width="50%">

## Dashboard

Quatre onglets : une vue d'ensemble (bus par étape d'adoption, électrique vs diesel), un classement, une vue par État et un export des données, avec des filtres sur le côté.

```bash
pip install -r requirements.txt
cd dashboard
streamlit run app.py
```

Pour relancer les notebooks, téléchargez le jeu de données sur le site du WRI et placez le dossier `electric_school_bus_adoption_dataset_v10_2026-06jun` dans `notebooks/`.

Fait avec Python, pandas, scikit-learn, SciPy, Matplotlib, Streamlit et Plotly.
