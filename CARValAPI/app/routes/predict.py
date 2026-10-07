from fastapi import APIRouter
from app.schemas.car_schema import CarInput, PredictionResponse, CurveInput, CurveResponse
from app.services.predictor import predict_car_price, predict_curve

router = APIRouter()


@router.get("/")
def root():
    return {"message": "CarVal backend is running"}


@router.get("/health")
def health():
    return {"status": "ok"}


@router.post("/predict", response_model=PredictionResponse)
def predict(car: CarInput):
    return predict_car_price(car)


@router.post("/predict/curve", response_model=CurveResponse)
def curve(payload: CurveInput):
    return predict_curve(payload.car, payload.mileages)