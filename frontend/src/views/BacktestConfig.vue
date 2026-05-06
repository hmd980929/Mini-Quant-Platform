<template>
  <div class="page-card">
    <h2 class="page-title">策略回测</h2>

    <a-alert
      message="当前版本内置双均线策略：短均线上穿长均线买入，下穿长均线卖出。"
      type="success"
      show-icon
      style="margin-bottom: 16px;"
    />

    <a-form :model="form" layout="vertical" style="max-width: 860px;">
      <a-row :gutter="16">
        <a-col :xs="24" :md="12">
          <a-form-item label="标的代码">
            <a-select v-model:value="form.symbol" placeholder="请先上传行情数据">
              <a-select-option v-for="item in marketFiles" :key="item.symbol" :value="item.symbol">
                {{ item.symbol }} ｜ {{ item.start_date }} ~ {{ item.end_date }}
              </a-select-option>
            </a-select>
          </a-form-item>
        </a-col>
        <a-col :xs="24" :md="12">
          <a-form-item label="初始资金">
            <a-input-number v-model:value="form.initial_cash" :min="1000" style="width: 100%" />
          </a-form-item>
        </a-col>
        <a-col :xs="24" :md="12">
          <a-form-item label="短均线周期">
            <a-input-number v-model:value="form.short_window" :min="1" style="width: 100%" />
          </a-form-item>
        </a-col>
        <a-col :xs="24" :md="12">
          <a-form-item label="长均线周期">
            <a-input-number v-model:value="form.long_window" :min="2" style="width: 100%" />
          </a-form-item>
        </a-col>
        <a-col :xs="24" :md="12">
          <a-form-item label="手续费率">
            <a-input-number v-model:value="form.fee_rate" :min="0" :max="0.1" :step="0.0001" style="width: 100%" />
          </a-form-item>
        </a-col>
        <a-col :xs="24" :md="12">
          <a-form-item label="滑点率">
            <a-input-number v-model:value="form.slippage_rate" :min="0" :max="0.1" :step="0.0001" style="width: 100%" />
          </a-form-item>
        </a-col>
        <a-col :xs="24" :md="12">
          <a-form-item label="开始日期，可选">
            <a-input v-model:value="form.start_date" placeholder="YYYY-MM-DD" />
          </a-form-item>
        </a-col>
        <a-col :xs="24" :md="12">
          <a-form-item label="结束日期，可选">
            <a-input v-model:value="form.end_date" placeholder="YYYY-MM-DD" />
          </a-form-item>
        </a-col>
      </a-row>

      <a-space>
        <a-button type="primary" size="large" :loading="running" @click="handleRun">
          运行回测
        </a-button>
        <a-button @click="loadMarketFiles">刷新标的</a-button>
      </a-space>
    </a-form>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import { getMarketFiles } from '../api/market'
import { runBacktest } from '../api/backtest'
import type { BacktestResult, MarketFile } from '../types'

const emit = defineEmits<{
  completed: [result: BacktestResult]
}>()

const marketFiles = ref<MarketFile[]>([])
const running = ref(false)

const form = reactive({
  symbol: '',
  initial_cash: 100000,
  short_window: 5,
  long_window: 20,
  fee_rate: 0.0003,
  slippage_rate: 0.0002,
  start_date: '',
  end_date: ''
})

async function loadMarketFiles() {
  try {
    marketFiles.value = await getMarketFiles()
    if (!form.symbol && marketFiles.value.length > 0) {
      form.symbol = marketFiles.value[0].symbol
    }
  } catch (error: any) {
    message.error(error.message)
  }
}

async function handleRun() {
  if (!form.symbol) {
    message.warning('请先选择标的代码')
    return
  }
  if (form.short_window >= form.long_window) {
    message.warning('短均线周期必须小于长均线周期')
    return
  }

  running.value = true
  try {
    const result = await runBacktest({
      symbol: form.symbol,
      initial_cash: Number(form.initial_cash),
      short_window: Number(form.short_window),
      long_window: Number(form.long_window),
      fee_rate: Number(form.fee_rate),
      slippage_rate: Number(form.slippage_rate),
      start_date: form.start_date || undefined,
      end_date: form.end_date || undefined
    })
    message.success('回测完成')
    emit('completed', result)
  } catch (error: any) {
    message.error(error.message)
  } finally {
    running.value = false
  }
}

onMounted(loadMarketFiles)
</script>
