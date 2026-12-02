from sklearn.ensemble import AdaBoostClassifier
from sklearn.tree import DecisionTreeClassifier


def features(row):
    knot=row["knot"]
    return [knot=="square",knot=="bowline",knot=="clove",row["tail_mm"],row["extension_mm"],row["peak_pull"]]


def classify(reference,pull):
    clf=AdaBoostClassifier(estimator=DecisionTreeClassifier(max_depth=1),n_estimators=65,
                           learning_rate=.65,random_state=78)
    clf.fit([features(r) for r in reference],[r["slip"] for r in reference])
    x=[features(pull)]
    index=list(clf.classes_).index(True)
    return bool(clf.predict(x)[0]),float(clf.predict_proba(x)[0,index])
