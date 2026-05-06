export interface MarketFile {
  id: number
  symbol: string
  filename: string
  row_count: number
  start_date: string
  end_date: string
  created_at: string
  updated_at: string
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

export interface PaperResetRequest {
  symbol: string
  initial_cash: number
  short_window: number
  long_window: number
  fee_rate: number
  slippage_rate: number
}

export interface PaperStepRequest {
  symbol: string
  auto_strategy: boolean
}

export interface PaperRunRequest {
  symbol: string
  steps: number
  auto_strategy: boolean
}

export interface PaperManualOrderRequest {
  symbol: string
  side: 'BUY' | 'SELL'
  quantity: number
}

export interface PaperSession {
  id: number
  symbol: string
  initial_cash: number
  cash: number
  position: number
  position_cost: number
  current_index: number
  short_window: number
  long_window: number
  fee_rate: number
  slippage_rate: number
  status: 'running' | 'finished'
  last_signal?: string
  last_message?: string
  progress: number
  total_bars: number
  next_index: number
  created_at: string
  updated_at: string
}

export interface PaperBar {
  date: string
  open: number
  high: number
  low: number
  close: number
  volume: number
  short_ma: number | null
  long_ma: number | null
}

export interface PaperPosition {
  symbol: string
  quantity: number
  avg_cost: number
  latest_price: number
  market_value: number
  position_cost: number
  unrealized_pnl: number
}

export interface PaperAccount {
  initial_cash: number
  cash: number
  market_value: number
  total_equity: number
  total_return: number
}

export interface PaperOrder {
  id: number
  order_date: string
  order_type: string
  side: 'BUY' | 'SELL'
  price: number
  quantity: number
  amount: number
  fee: number
  status: string
  remark: string
  created_at: string
}

export interface PaperTrade {
  id: number
  trade_date: string
  side: 'BUY' | 'SELL'
  price: number
  quantity: number
  amount: number
  fee: number
  pnl?: number | null
  created_at: string
}

export interface PaperEquityItem extends EquityItem {
  close_price: number
}

export interface PaperState {
  session: PaperSession
  current_bar: PaperBar | null
  position: PaperPosition
  account: PaperAccount
  orders: PaperOrder[]
  trades: PaperTrade[]
  equity_curve: PaperEquityItem[]
}
