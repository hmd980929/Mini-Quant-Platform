<template>
  <div>
    <div class="page-card">
      <h2 class="page-title">模拟实盘</h2>
      <a-alert message="Paper Trading：使用本地行情文件逐根回放，生成模拟订单、成交、持仓和资金曲线；不会真实下单。先在真实行情页拉取历史日 K，可用真实历史数据模拟。" type="info" show-icon style="margin-bottom:16px" />
      <a-form :model="form" layout="vertical">
        <a-row :gutter="16">
          <a-col :xs="24" :md="6"><a-form-item label="标的代码"><a-input v-model:value="form.symbol" placeholder="000001" /></a-form-item></a-col>
          <a-col :xs="24" :md="6"><a-form-item label="数据源标记"><a-select v-model:value="form.data_source"><a-select-option value="local">本地行情</a-select-option><a-select-option value="akshare_history">AkShare 历史行情</a-select-option></a-select></a-form-item></a-col>
          <a-col :xs="24" :md="6"><a-form-item label="初始资金"><a-input-number v-model:value="form.initial_cash" :min="1000" style="width:100%" /></a-form-item></a-col>
          <a-col :xs="24" :md="6"><a-form-item label="连续回放根数"><a-input-number v-model:value="runSteps" :min="1" :max="500" style="width:100%" /></a-form-item></a-col>
          <a-col :xs="24" :md="6"><a-form-item label="短均线"><a-input-number v-model:value="form.short_window" :min="1" style="width:100%" /></a-form-item></a-col>
          <a-col :xs="24" :md="6"><a-form-item label="长均线"><a-input-number v-model:value="form.long_window" :min="2" style="width:100%" /></a-form-item></a-col>
          <a-col :xs="24" :md="6"><a-form-item label="手续费率"><a-input-number v-model:value="form.fee_rate" :min="0" :max="0.1" :step="0.0001" style="width:100%" /></a-form-item></a-col>
          <a-col :xs="24" :md="6"><a-form-item label="滑点率"><a-input-number v-model:value="form.slippage_rate" :min="0" :max="0.1" :step="0.0001" style="width:100%" /></a-form-item></a-col>
        </a-row>
        <a-space wrap><a-button type="primary" :loading="loading" @click="handleReset">重置模拟账户</a-button><a-button :loading="loading" @click="handleLoadState">刷新状态</a-button><a-button :disabled="!state" :loading="loading" @click="handleStep">单步回放</a-button><a-button :disabled="!state" :loading="loading" @click="handleRun">连续回放</a-button><a-switch v-model:checked="autoStrategy" checked-children="自动策略" un-checked-children="只回放" /></a-space>
      </a-form>
    </div>
    <template v-if="state">
      <div class="metric-grid top-gap"><MetricCard label="总资产" :value="money(state.account.total_equity)" /><MetricCard label="可用现金" :value="money(state.account.cash)" /><MetricCard label="持仓市值" :value="money(state.account.market_value)" /><MetricCard label="收益率" :value="percent(state.account.total_return)" /></div>
      <div class="grid-2 top-gap">
        <div class="page-card"><h3>当前行情</h3><a-descriptions v-if="state.current_bar" bordered size="small" :column="2"><a-descriptions-item label="日期">{{ state.current_bar.date }}</a-descriptions-item><a-descriptions-item label="进度">{{ state.session.current_index + 1 }} / {{ state.session.total_bars }}</a-descriptions-item><a-descriptions-item label="开盘">{{ state.current_bar.open }}</a-descriptions-item><a-descriptions-item label="收盘">{{ state.current_bar.close }}</a-descriptions-item><a-descriptions-item label="短均线">{{ state.current_bar.short_ma ?? '-' }}</a-descriptions-item><a-descriptions-item label="长均线">{{ state.current_bar.long_ma ?? '-' }}</a-descriptions-item><a-descriptions-item label="信号"><a-tag>{{ state.session.last_signal }}</a-tag></a-descriptions-item><a-descriptions-item label="状态"><a-tag>{{ state.session.status }}</a-tag></a-descriptions-item></a-descriptions><a-empty v-else description="还没有开始回放" /><a-progress :percent="state.session.progress" style="margin-top:16px" /><p class="muted">{{ state.session.last_message }}</p></div>
        <div class="page-card"><h3>模拟持仓 / 手动下单</h3><a-descriptions bordered size="small" :column="2"><a-descriptions-item label="数量">{{ state.position.quantity }}</a-descriptions-item><a-descriptions-item label="最新价">{{ state.position.latest_price }}</a-descriptions-item><a-descriptions-item label="平均成本">{{ state.position.avg_cost }}</a-descriptions-item><a-descriptions-item label="浮动盈亏">{{ money(state.position.unrealized_pnl) }}</a-descriptions-item></a-descriptions><a-divider /><a-space wrap><a-input-number v-model:value="manualQuantity" :min="1" /><a-button :disabled="!state.current_bar" :loading="loading" @click="handleManualOrder('BUY')">模拟买入</a-button><a-button danger :disabled="!state.current_bar" :loading="loading" @click="handleManualOrder('SELL')">模拟卖出</a-button></a-space></div>
      </div>
      <div class="page-card top-gap"><h3>模拟资金曲线</h3><EquityChart :data="state.equity_curve" /></div>
      <div class="grid-2 top-gap"><div class="page-card"><h3>模拟订单</h3><a-table :columns="orderColumns" :data-source="state.orders" row-key="id" size="small" :pagination="{ pageSize: 8 }" /></div><div class="page-card"><h3>模拟成交</h3><a-table :columns="tradeColumns" :data-source="state.trades" row-key="id" size="small" :pagination="{ pageSize: 8 }" /></div></div>
    </template>
  </div>
</template>
<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import MetricCard from '../components/MetricCard.vue'
import EquityChart from '../components/EquityChart.vue'
import { getPaperState, listPaperSessions, placePaperOrder, resetPaperSession, runPaperSession, stepPaperSession } from '../api/paper'
import type { PaperState } from '../types'
const loading = ref(false)
const autoStrategy = ref(true)
const runSteps = ref(20)
const manualQuantity = ref(100)
const state = ref<PaperState | null>(null)
const form = reactive({ symbol: '000001', data_source: 'local', initial_cash: 100000, short_window: 5, long_window: 20, fee_rate: 0.0003, slippage_rate: 0.0002 })
const orderColumns = [{ title: '日期', dataIndex: 'order_date' }, { title: '方向', dataIndex: 'side' }, { title: '价格', dataIndex: 'price' }, { title: '数量', dataIndex: 'quantity' }, { title: '金额', dataIndex: 'amount' }, { title: '状态', dataIndex: 'status' }, { title: '备注', dataIndex: 'remark' }]
const tradeColumns = [{ title: '日期', dataIndex: 'trade_date' }, { title: '方向', dataIndex: 'side' }, { title: '价格', dataIndex: 'price' }, { title: '数量', dataIndex: 'quantity' }, { title: '金额', dataIndex: 'amount' }, { title: '手续费', dataIndex: 'fee' }, { title: '盈亏', dataIndex: 'pnl' }]
function validate() { if (!form.symbol.trim()) { message.warning('请输入标的代码'); return false } if (form.short_window >= form.long_window) { message.warning('短均线周期必须小于长均线周期'); return false } return true }
async function handleReset() { if (!validate()) return; loading.value = true; try { const res = await resetPaperSession({ ...form, symbol: form.symbol.trim() }); state.value = res.state; message.success(res.message) } catch (e: any) { message.error(e.message) } finally { loading.value = false } }
async function handleLoadState() { loading.value = true; try { state.value = await getPaperState(form.symbol.trim()); message.success('状态已刷新') } catch (e: any) { message.error(e.message) } finally { loading.value = false } }
async function handleStep() { loading.value = true; try { const res = await stepPaperSession({ symbol: form.symbol.trim(), auto_strategy: autoStrategy.value }); state.value = res.state; message.success(res.message) } catch (e: any) { message.error(e.message) } finally { loading.value = false } }
async function handleRun() { loading.value = true; try { const res = await runPaperSession({ symbol: form.symbol.trim(), steps: runSteps.value, auto_strategy: autoStrategy.value }); state.value = res.last_result.state; message.success(res.message) } catch (e: any) { message.error(e.message) } finally { loading.value = false } }
async function handleManualOrder(side: 'BUY' | 'SELL') { loading.value = true; try { const res = await placePaperOrder({ symbol: form.symbol.trim(), side, quantity: manualQuantity.value }); state.value = res.state; message.success(res.message) } catch (e: any) { message.error(e.message) } finally { loading.value = false } }
function money(v: number) { return `¥${Number(v).toLocaleString(undefined, { maximumFractionDigits: 2 })}` }
function percent(v: number) { return `${(Number(v) * 100).toFixed(2)}%` }
onMounted(async () => { try { const sessions = await listPaperSessions(); if (sessions.length) { form.symbol = sessions[0].symbol; state.value = await getPaperState(form.symbol) } } catch {} })
</script>
