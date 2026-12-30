from .engine import simulate, number


def compare(data):
    results, errors = [], {}
    for name in data["plans"]:
        try:
            results.append(simulate(data, name))
        except KeyError as exc:
            errors[name] = f"Eksik veri {exc}"
        except (TypeError, ValueError, AttributeError) as exc:
            errors[name] = str(exc)
    return sorted(results, key=lambda r: (r.seconds, r.gold)), errors


def recommend(results, budget):
    limit = number(budget)
    return min((r for r in results if r.gold <= limit),
               key=lambda r: (r.seconds, r.gold), default=None)
