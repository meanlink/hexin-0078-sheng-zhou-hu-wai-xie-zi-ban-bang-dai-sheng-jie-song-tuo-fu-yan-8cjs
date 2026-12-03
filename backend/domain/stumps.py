from sklearn.ensemble import AdaBoostClassifier
from sklearn.tree import DecisionTreeClassifier

EXTENSION_FEATURE = 4


def features(row):
    knot=row["knot"]
    return [knot=="square",knot=="bowline",knot=="clove",row["tail_mm"],row["extension_mm"],row["peak_pull"]]


def fit(reference):
    clf=AdaBoostClassifier(estimator=DecisionTreeClassifier(max_depth=1),n_estimators=65,
                           learning_rate=.65,random_state=78)
    clf.fit([features(r) for r in reference],[r["slip"] for r in reference])
    return clf


def split_points(clf):
    """Extension values where the ensemble's vote can change."""
    points=set()
    for estimator in clf.estimators_:
        tree=estimator.tree_
        for node in range(tree.node_count):
            if tree.children_left[node]!=-1 and tree.feature[node]==EXTENSION_FEATURE:
                points.add(float(tree.threshold[node]))
    return sorted(points)


def predicts_slip(clf,pull):
    index=list(clf.classes_).index(True)
    return bool(clf.predict([features(pull)])[0]),float(clf.predict_proba([features(pull)])[0,index])


def slip_intervals(clf,pull,low,high):
    """Intervals inside [low,high] where the restored extension is judged loose."""
    if high<=low:
        return []
    import math
    cuts=[low]+[point for point in split_points(clf)
                if low<point<high and math.isfinite(point)]+[high]
    intervals=[]
    for start,end in zip(cuts,cuts[1:]):
        if end<=start:
            continue
        probe=dict(pull,extension_mm=(start+end)/2)
        loose,_=predicts_slip(clf,probe)
        if not loose:
            continue
        if intervals and intervals[-1][1]==start:
            intervals[-1]=(intervals[-1][0],end)
        else:
            intervals.append((start,end))
    return intervals


def classify(reference,pull):
    clf=fit(reference)
    return predicts_slip(clf,pull)
