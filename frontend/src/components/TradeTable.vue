<template>
  <a-table
    :columns="columns"
    :data-source="data"
    :pagination="{ pageSize: 8 }"
    row-key="date"
    size="middle"
  >
    <template #bodyCell="{ column, record }">
      <template v-if="column.dataIndex === 'type'">
        <a-tag :color="record.type === 'BUY' ? 'green' : 'red'">
          {{ record.type === 'BUY' ? '买入' : '卖出' }}
        </a-tag>
      </template>
      <template v-if="column.dataIndex === 'pnl'">
        <span :class="Number(record.pnl || 0) >= 0 ? 'profit' : 'loss'">
          {{ record.pnl ?? '-' }}
        </span>
      </template>
    </template>
  </a-table>
</template>

<script setup lang="ts">
import type { TradeItem } from '../types'

defineProps<{
  data: TradeItem[]
}>()

const columns = [
  { title: '日期', dataIndex: 'date' },
  { title: '方向', dataIndex: 'type' },
  { title: '价格', dataIndex: 'price' },
  { title: '数量', dataIndex: 'quantity' },
  { title: '成交金额', dataIndex: 'amount' },
  { title: '手续费', dataIndex: 'fee' },
  { title: '盈亏', dataIndex: 'pnl' }
]
</script>

<style scoped>
.profit {
  color: #16a34a;
  font-weight: 700;
}

.loss {
  color: #dc2626;
  font-weight: 700;
}
</style>
