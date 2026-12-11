import json

from mlops.retraining.retrain import retrain

if __name__ == "__main__":
    print(json.dumps(retrain(), indent=2))