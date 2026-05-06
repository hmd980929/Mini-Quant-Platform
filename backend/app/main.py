from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.backtest import router as backtest_router
from app.api.market import router as market_router
from app.api.paper import router as paper_router
from app.db import init_db

app = FastAPI(
    title="Mini Quant Platform API",
    description="学习版量化交易回测 + 真实行情 + 模拟实盘平台 API",
    version="1.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/health")
def health_check():
    return {"status": "ok", "message": "Mini Quant Platform API is running", "version": "1.2.0"}


app.include_router(market_router, prefix="/api/market", tags=["market"])
app.include_router(backtest_router, prefix="/api/backtest", tags=["backtest"])
app.include_router(paper_router, prefix="/api/paper", tags=["paper-trading"])
