"""Input-validated scoring for new calls, without changing archived score paths."""
from .base import BaseDetector, UnscorableInputError


class ValidatedDetector(BaseDetector):
    """Use checked scoring through the normal score/predict/matrix entry points.

    Unscorable inputs raise UnscorableInputError. Successful calls may return
    any valid score, including exactly 0.5, without an abstention label.
    """

    raises_on_unscorable_input = True

    def __init__(self, detector: BaseDetector):
        self.detector = detector
        self.name = detector.name + "_validated"
        self.last_details = None

    def validate_input(self, text):
        self.detector.validate_input(text)

    def score(self, text):
        self.last_details = {"status": "running", "score": None}
        try:
            score = self.detector.score_checked(text)
        except UnscorableInputError as error:
            self.last_details.update(status="unable_to_judge", reason=error.reason)
            raise
        except Exception as error:
            self.last_details.update(status="failed", error={"type": type(error).__name__,
                                                             "message": str(error)})
            raise
        else:
            self.last_details.update(status="scored", score=score)
            return score
        finally:
            self.last_details["detector_details"] = getattr(self.detector, "last_details", None)

    def model_metadata(self):
        underlying = getattr(self.detector, "model_metadata", lambda: {"name": self.detector.name})()
        return {"underlying": underlying, "input_validation": {
            "entrypoint": "score_checked", "failure": "UnscorableInputError",
            "min_english_words": self.detector.min_input_words,
            "status_from_numeric_score": False}}
