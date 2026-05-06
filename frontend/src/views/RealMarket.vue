<template>
  <div class="page-card">
    <h2 class="page-title">真实行情</h2>
    <a-alert message="数据来自 AkShare。这里获取真实行情快照和历史日 K，但不会连接券商，不会真实下单。" type="warning" show-icon style="margin-bottom: 16px" />
    <div class="grid-2">
      <div>
        <h3>实时行情快照</h3>
        <a-space wrap>
          <a-input v-model:value="quoteSymbol" placeholder="000001" style="width: 160px" />
          <a-button type="primary" :loading="quoteLoading" @click="loadQuote">查询单只股票</a-button>
          <a-input v-model:value="keyword" placeholder="搜索代码/名称" style="width: 160px" />
          <a-button :loading="listLoading" @click="loadQuotes">拉取行情列表</a-button>
        </a-space>
        <div v-if="quote" class="page-card top-gap inner-card">
          <h3>{{ quote.name }} {{ quote.symbol }}</h3>
          <div class="metric-grid">
            <MetricCard label="最新价" :value="nullable(quote.price)" />
            <MetricCard label="涨跌幅" :value="percentNumber(quote.change_percent)" />
            <MetricCard label="今开" :value="nullable(quote.open_price)" />
            <MetricCard label="成交额" :value="bigNumber(quote.amount)" />
          </div>
          <p class="muted">行情时间：{{ quote.quote_time }}</p>
        </div>
      </div>
      <div>
        <h3>拉取历史日 K</h3>
        <a-form :model="historyForm" layout="vertical">
          <a-form-item label="股票代码"><a-input v-model:value="historyForm.symbol" placeholder="000001" /></a-form-item>
          <a-form-item label="开始日期"><a-input v-model:value="historyForm.start_date" placeholder="2024-01-01" /></a-form-item>
          <a-form-item label="结束日期"><a-input v-model:value="historyForm.end_date" placeholder="2024-12-31" /></a-form-item>
          <a-form-item label="复权"><a-select v-model:value="historyForm.adjust"><a-select-option value="qfq">前复权 qfq</a-select-option><a-select-option value="hfq">后复权 hfq</a-select-option><a-select-option value="">不复权</a-select-option></a-select></a-form-item>
          <a-button type="primary" :loading="historyLoading" @click="handleDownloadHistory">拉取并保存为本地行情</a-button>
        </a-form>
        <p class="muted top-gap">保存后可在「行情数据」「策略回测」「模拟实盘」中使用。</p>
      </div>
    </div>
    <a-divider />
    <h3>行情列表</h3>
    <a-table :columns="quoteColumns" :data-source="quotes" :loading="listLoading" row-key="symbol" :pagination="{ pageSize: 10 }" size="small">
      <template #bodyCell="{ column, record }">
        <template v-if="column.dataIndex === 'change_percent'"><span :class="Number(record.change_percent || 0) >= 0 ? 'profit' : 'loss'">{{ percentNumber(record.change_percent) }}</span></template>
      </template>
    </a-table>
  </div>
</template>
<script setup lang="ts">
import { reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import MetricCard from '../components/MetricCard.vue'
import { downloadHistory, getRealtimeQuote, getRealtimeQuotes } from '../api/market'
import type { RealQuote } from '../types'
const quoteSymbol = ref('000001')
const keyword = ref('')
const quote = ref<RealQuote | null>(null)
const quotes = ref<RealQuote[]>([])
const quoteLoading = ref(false)
const listLoading = ref(false)
const historyLoading = ref(false)
const historyForm = reactive({ symbol: '000001', start_date: '2024-01-01', end_date: '2024-12-31', adjust: 'qfq' })
const quoteColumns = [{ title: '代码', dataIndex: 'symbol' }, { title: '名称', dataIndex: 'name' }, { title: '最新价', dataIndex: 'price' }, { title: '涨跌幅', dataIndex: 'change_percent' }, { title: '成交量', dataIndex: 'volume' }, { title: '成交额', dataIndex: 'amount' }, { title: '时间', dataIndex: 'quote_time' }]
function nullable(v: number | null) { return v === null || v === undefined ? '-' : Number(v).toFixed(2) }
function percentNumber(v: number | null) { return v === null || v === undefined ? '-' : `${Number(v).toFixed(2)}%` }
function bigNumber(v: number | null) { if (v === null || v === undefined) return '-'; if (Math.abs(v) >= 100000000) return `${(v / 100000000).toFixed(2)}亿`; if (Math.abs(v) >= 10000) return `${(v / 10000).toFixed(2)}万`; return String(v) }
async function loadQuote() { quoteLoading.value = true; try { quote.value = await getRealtimeQuote(quoteSymbol.value.trim()); message.success('行情已刷新') } catch (e: any) { message.error(e.message) } finally { quoteLoading.value = false } }
async function loadQuotes() { listLoading.value = true; try { quotes.value = await getRealtimeQuotes(keyword.value.trim(), 80); message.success('行情列表已刷新') } catch (e: any) { message.error(e.message) } finally { listLoading.value = false } }
async function handleDownloadHistory() { historyLoading.value = true; try { const res = await downloadHistory({ ...historyForm }); message.success(`${res.message}：${res.row_count} 行`) } catch (e: any) { message.error(e.message) } finally { historyLoading.value = false } }
</script>
<style scoped>.inner-card { box-shadow: none; border: 1px solid #edf0f7; }</style>
