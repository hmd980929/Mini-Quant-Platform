export interface MarketFile {
  id: number
  symbol: string
  filename: string
  row_count: number
  start_date: string
  end_date: string
  source: string
  created_at: string
  updated_at: string
}

export interface RealQuote {
  symbol: string
  name: string
  price: number | null
  change_percent: number | null
  change_amount: number | null
  open_price: number | null
  high_price: number | null
  low_price: number | null
  prev_close: number | null
  volume: number | null
  amount: number | null
  source: string
  quote_time: string
}

export interface BacktestRequest {
  symbol: string
  initial_cash: number
  short_window: number
  long_window: number
  fee_rate: number
  slippage_rate: number
  start_date?: string
  end_date?: string
}

export interface TradeItem {
  date: string
  type: 'BUY' | 'SELL'
  price: number
  quantity: number
  amount: number
  fee: number
  pnl?: number | null
}

export interface EquityItem {
  date: string
  cash: number
  position: number
  market_value: number
  total_equity: number
}

export interface ChartItem {
  date: string
  open: number
  high: number
  low: number
  close: number
  short_ma: number | null
  long_ma: number | null
}

export interface BacktestResult {
  task_id: number
  symbol: string
  strategy_name: string
  initial_cash: number
  final_equity: number
  total_return: number
  annual_return: number
  max_drawdown: number
  win_rate: number
  trade_count: number
  start_date: string
  end_date: string
  trades: TradeItem[]
  equity_curve: EquityItem[]
  chart_data: ChartItem[]
}

export interface PaperState {
  session: any
  current_bar: any | null
  position: any
  account: any
  orders: any[]
  trades: any[]
  equity_curve: EquityItem[]
}
