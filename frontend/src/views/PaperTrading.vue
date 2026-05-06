<template>
  <div class="paper-page">
    <div class="page-card">
      <div class="page-header">
        <div>
          <h2 class="page-title">模拟实盘</h2>
          <p class="muted">本页面只做 Paper Trading：使用本地 CSV 行情回放，所有订单和成交都只写入本地数据库，不会连接券商，也不会真实下单。</p>
        </div>
        <a-tag color="orange">SIMULATED ONLY</a-tag>
      </div>

      <a-alert
        message="模拟规则：每点击一次“单步回放”，系统向前读取一根 K 线；开启自动策略时，双均线金叉模拟买入，死叉模拟卖出。"
        type="info"
        show-icon
        style="margin: 16px 0;"
      />

      <a-form :model="form" layout="vertical">
        <a-row :gutter="16">
          <a-col :xs="24" :md="8">
            <a-form-item label="标的代码">
              <a-input v-model:value="form.symbol" placeholder="例如：000001" />
              <div class="field-tip">内置示例可直接填 000001；也可以先在“行情数据”上传自己的 CSV。</div>
            </a-form-item>
          </a-col>
          <a-col :xs="24" :md="8">
            <a-form-item label="初始资金">
              <a-input-number v-model:value="form.initial_cash" :min="1000" style="width: 100%" />
            </a-form-item>
          </a-col>
          <a-col :xs="24" :md="8">
            <a-form-item label="连续回放根数">
              <a-input-number v-model:value="runSteps" :min="1" :max="500" style="width: 100%" />
            </a-form-item>
          </a-col>
          <a-col :xs="24" :md="6">
            <a-form-item label="短均线周期">
              <a-input-number v-model:value="form.short_window" :min="1" style="width: 100%" />
            </a-form-item>
          </a-col>
          <a-col :xs="24" :md="6">
            <a-form-item label="长均线周期">
              <a-input-number v-model:value="form.long_window" :min="2" style="width: 100%" />
            </a-form-item>
          </a-col>
          <a-col :xs="24" :md="6">
            <a-form-item label="手续费率">
              <a-input-number v-model:value="form.fee_rate" :min="0" :max="0.1" :step="0.0001" style="width: 100%" />
            </a-form-item>
          </a-col>
          <a-col :xs="24" :md="6">
            <a-form-item label="滑点率">
              <a-input-number v-model:value="form.slippage_rate" :min="0" :max="0.1" :step="0.0001" style="width: 100%" />
            </a-form-item>
          </a-col>
        </a-row>

        <div class="action-row">
          <a-space wrap>
            <a-button type="primary" :loading="loading" @click="handleReset">重置模拟账户</a-button>
            <a-button :loading="loading" @click="handleLoadState">刷新状态</a-button>
            <a-button :disabled="!state" :loading="loading" @click="handleStep">单步回放</a-button>
            <a-button :disabled="!state" :loading="loading" @click="handleRun">连续回放 {{ runSteps }} 根</a-button>
            <a-switch v-model:checked="autoStrategy" checked-children="自动策略" un-checked-children="只回放" />
          </a-space>
        </div>
      </a-form>
    </div>

    <template v-if="state">
      <div class="metric-grid top-gap">
        <MetricCard label="总资产" :value="money(state.account.total_equity)" />
        <MetricCard label="可用现金" :value="money(state.account.cash)" />
        <MetricCard label="持仓市值" :value="money(state.account.market_value)" />
        <MetricCard label="模拟收益率" :value="percent(state.account.total_return)" />
      </div>

      <div class="grid-2 top-gap">
        <div class="page-card">
          <h3 class="section-title">当前行情</h3>
          <a-descriptions v-if="state.current_bar" bordered size="small" :column="2">
            <a-descriptions-item label="日期">{{ state.current_bar.date }}</a-descriptions-item>
            <a-descriptions-item label="进度">{{ state.session.current_index + 1 }} / {{ state.session.total_bars }}</a-descriptions-item>
            <a-descriptions-item label="开盘">{{ state.current_bar.open }}</a-descriptions-item>
            <a-descriptions-item label="收盘">{{ state.current_bar.close }}</a-descriptions-item>
            <a-descriptions-item label="最高">{{ state.current_bar.high }}</a-descriptions-item>
            <a-descriptions-item label="最低">{{ state.current_bar.low }}</a-descriptions-item>
            <a-descriptions-item label="短均线">{{ formatNullable(state.current_bar.short_ma) }}</a-descriptions-item>
            <a-descriptions-item label="长均线">{{ formatNullable(state.current_bar.long_ma) }}</a-descriptions-item>
            <a-descriptions-item label="最近信号">
              <a-tag :color="signalColor(state.session.last_signal)">{{ state.session.last_signal || '-' }}</a-tag>
            </a-descriptions-item>
            <a-descriptions-item label="状态">
              <a-tag :color="state.session.status === 'finished' ? 'default' : 'green'">{{ state.session.status }}</a-tag>
            </a-descriptions-item>
          </a-descriptions>
          <a-empty v-else description="还没有开始回放，请点击单步回放" />
          <a-progress :percent="state.session.progress" style="margin-top: 16px;" />
          <p class="muted" style="margin-top: 8px;">{{ state.session.last_message }}</p>
        </div>

        <div class="page-card">
          <h3 class="section-title">模拟持仓</h3>
          <a-descriptions bordered size="small" :column="2">
            <a-descriptions-item label="标的">{{ state.position.symbol }}</a-descriptions-item>
            <a-descriptions-item label="数量">{{ state.position.quantity }}</a-descriptions-item>
            <a-descriptions-item label="平均成本">{{ state.position.avg_cost }}</a-descriptions-item>
            <a-descriptions-item label="最新价">{{ state.position.latest_price }}</a-descriptions-item>
            <a-descriptions-item label="持仓成本">{{ money(state.position.position_cost) }}</a-descriptions-item>
            <a-descriptions-item label="浮动盈亏">{{ money(state.position.unrealized_pnl) }}</a-descriptions-item>
          </a-descriptions>

          <a-divider />

          <h3 class="section-title">手动模拟下单</h3>
          <a-space wrap>
            <a-input-number v-model:value="manualQuantity" :min="1" placeholder="数量" />
            <a-button :disabled="!state.current_bar" :loading="loading" @click="handleManualOrder('BUY')">模拟买入</a-button>
            <a-button danger :disabled="!state.current_bar" :loading="loading" @click="handleManualOrder('SELL')">模拟卖出</a-button>
          </a-space>
          <div class="field-tip">手动下单按当前 K 线收盘价模拟成交，并计入手续费/滑点。</div>
        </div>
      </div>

      <div class="page-card top-gap">
        <h3 class="section-title">模拟资金曲线</h3>
        <EquityChart :data="state.equity_curve" />
      </div>

      <div class="grid-2 top-gap">
        <div class="page-card">
          <h3 class="section-title">模拟订单</h3>
          <a-table :columns="orderColumns" :data-source="state.orders" :pagination="{ pageSize: 8 }" row-key="id" size="small">
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'side'">
                <a-tag :color="record.side === 'BUY' ? 'green' : 'red'">{{ record.side }}</a-tag>
              </template>
            </template>
          </a-table>
        </div>

        <div class="page-card">
          <h3 class="section-title">模拟成交</h3>
          <a-table :columns="tradeColumns" :data-source="state.trades" :pagination="{ pageSize: 8 }" row-key="id" size="small">
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'side'">
                <a-tag :color="record.side === 'BUY' ? 'green' : 'red'">{{ record.side }}</a-tag>
              </template>
              <template v-if="column.key === 'pnl'">
                <span :class="Number(record.pnl || 0) >= 0 ? 'profit' : 'loss'">{{ record.pnl ?? '-' }}</span>
              </template>
            </template>
          </a-table>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import MetricCard from '../components/MetricCard.vue'
import EquityChart from '../components/EquityChart.vue'
import { getMarketFiles } from '../api/market'
import {
  getPaperState,
  listPaperSessions,
  placePaperOrder,
  resetPaperSession,
  runPaperSession,
  stepPaperSession
} from '../api/paper'
import type { PaperState } from '../types'

const loading = ref(false)
const autoStrategy = ref(true)
const runSteps = ref(20)
const manualQuantity = ref(100)
const state = ref<PaperState | null>(null)

const form = reactive({
  symbol: '000001',
  initial_cash: 100000,
  short_window: 5,
  long_window: 20,
  fee_rate: 0.0003,
  slippage_rate: 0.0002
})

const orderColumns = [
  { title: '日期', dataIndex: 'order_date', key: 'order_date' },
  { title: '方向', dataIndex: 'side', key: 'side' },
  { title: '类型', dataIndex: 'order_type', key: 'order_type' },
  { title: '价格', dataIndex: 'price', key: 'price' },
  { title: '数量', dataIndex: 'quantity', key: 'quantity' },
  { title: '金额', dataIndex: 'amount', key: 'amount' },
  { title: '状态', dataIndex: 'status', key: 'status' },
  { title: '备注', dataIndex: 'remark', key: 'remark' }
]

const tradeColumns = [
  { title: '日期', dataIndex: 'trade_date', key: 'trade_date' },
  { title: '方向', dataIndex: 'side', key: 'side' },
  { title: '价格', dataIndex: 'price', key: 'price' },
  { title: '数量', dataIndex: 'quantity', key: 'quantity' },
  { title: '金额', dataIndex: 'amount', key: 'amount' },
  { title: '手续费', dataIndex: 'fee', key: 'fee' },
  { title: '已实现盈亏', dataIndex: 'pnl', key: 'pnl' }
]

function validateForm() {
  if (!form.symbol.trim()) {
    message.warning('请输入标的代码')
    return false
  }
  if (form.short_window >= form.long_window) {
    message.warning('短均线周期必须小于长均线周期')
    return false
  }
  return true
}

async function handleReset() {
  if (!validateForm()) return
  loading.value = true
  try {
    const result = await resetPaperSession({ ...form, symbol: form.symbol.trim() })
    state.value = result.state
    message.success(result.message)
  } catch (error: any) {
    message.error(error.message)
  } finally {
    loading.value = false
  }
}

async function handleLoadState() {
  if (!form.symbol.trim()) {
    message.warning('请输入标的代码')
    return
  }
  loading.value = true
  try {
    state.value = await getPaperState(form.symbol.trim())
    message.success('状态已刷新')
  } catch (error: any) {
    message.error(error.message)
  } finally {
    loading.value = false
  }
}

async function handleStep() {
  if (!form.symbol.trim()) return
  loading.value = true
  try {
    const result = await stepPaperSession({ symbol: form.symbol.trim(), auto_strategy: autoStrategy.value })
    state.value = result.state
    message.success(result.message)
  } catch (error: any) {
    message.error(error.message)
  } finally {
    loading.value = false
  }
}

async function handleRun() {
  if (!form.symbol.trim()) return
  loading.value = true
  try {
    const result = await runPaperSession({
      symbol: form.symbol.trim(),
      steps: Number(runSteps.value),
      auto_strategy: autoStrategy.value
    })
    state.value = result.last_result.state
    message.success(result.message)
  } catch (error: any) {
    message.error(error.message)
  } finally {
    loading.value = false
  }
}

async function handleManualOrder(side: 'BUY' | 'SELL') {
  if (!form.symbol.trim()) return
  loading.value = true
  try {
    const result = await placePaperOrder({
      symbol: form.symbol.trim(),
      side,
      quantity: Number(manualQuantity.value)
    })
    state.value = result.state
    message.success(result.message)
  } catch (error: any) {
    message.error(error.message)
  } finally {
    loading.value = false
  }
}

function money(value: number) {
  return `¥${Number(value).toLocaleString(undefined, { maximumFractionDigits: 2 })}`
}

function percent(value: number) {
  return `${(Number(value) * 100).toFixed(2)}%`
}

function formatNullable(value: number | null | undefined) {
  return value === null || value === undefined ? '-' : value
}

function signalColor(signal?: string) {
  if (signal === 'BUY') return 'green'
  if (signal === 'SELL') return 'red'
  if (signal === 'END') return 'default'
  if (signal === 'INIT') return 'blue'
  return 'orange'
}

onMounted(async () => {
  try {
    const [marketFiles, sessions] = await Promise.all([getMarketFiles(), listPaperSessions()])
    if (sessions.length > 0) {
      form.symbol = sessions[0].symbol
      state.value = await getPaperState(form.symbol)
      return
    }
    if (marketFiles.length > 0) {
      form.symbol = marketFiles[0].symbol
    }
  } catch {
    // 首次启动没有模拟账户是正常情况，页面保留默认 000001 示例标的。
  }
})
</script>

<style scoped>
.paper-page {
  display: flex;
  flex-direction: column;
}

.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.page-header p {
  margin: 0;
}

.action-row {
  margin-top: 4px;
}

.field-tip {
  margin-top: 6px;
  color: #667085;
  font-size: 12px;
}

.top-gap {
  margin-top: 16px;
}

.grid-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.section-title {
  margin: 0 0 14px;
  font-size: 16px;
  font-weight: 700;
}

.profit {
  color: #16a34a;
}

.loss {
  color: #dc2626;
}

@media (max-width: 1100px) {
  .grid-2 {
    grid-template-columns: 1fr;
  }
}
</style>
