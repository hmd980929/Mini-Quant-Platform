<template>
  <div class="page-card">
    <h2 class="page-title">回测历史</h2>
    <a-space style="margin-bottom: 16px;">
      <a-button @click="loadTasks">刷新</a-button>
    </a-space>

    <a-table
      :columns="columns"
      :data-source="tasks"
      :loading="loading"
      row-key="id"
      :pagination="{ pageSize: 10 }"
    >
      <template #bodyCell="{ column, record }">
        <template v-if="column.dataIndex === 'total_return' || column.dataIndex === 'annual_return' || column.dataIndex === 'max_drawdown' || column.dataIndex === 'win_rate'">
          {{ percent(record[column.dataIndex]) }}
        </template>
      </template>
    </a-table>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { message } from 'ant-design-vue'
import { getBacktestTasks } from '../api/backtest'

const tasks = ref<any[]>([])
const loading = ref(false)

const columns = [
  { title: 'ID', dataIndex: 'id' },
  { title: '标的', dataIndex: 'symbol' },
  { title: '策略', dataIndex: 'strategy_name' },
  { title: '初始资金', dataIndex: 'initial_cash' },
  { title: '短均线', dataIndex: 'short_window' },
  { title: '长均线', dataIndex: 'long_window' },
  { title: '最终资金', dataIndex: 'final_equity' },
  { title: '总收益率', dataIndex: 'total_return' },
  { title: '最大回撤', dataIndex: 'max_drawdown' },
  { title: '胜率', dataIndex: 'win_rate' },
  { title: '创建时间', dataIndex: 'created_at' }
]

function percent(value: number) {
  return `${(Number(value || 0) * 100).toFixed(2)}%`
}

async function loadTasks() {
  loading.value = true
  try {
    tasks.value = await getBacktestTasks()
  } catch (error: any) {
    message.error(error.message)
  } finally {
    loading.value = false
  }
}

onMounted(loadTasks)
</script>
