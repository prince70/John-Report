<template>
  <Layout :breadcrumbItems="breadcrumbItems">
    <div class="report-container">
      <!-- 筛选卡片 -->
      <div class="el-card is-always-shadow mb-4">
        <div class="el-card__body">
          <el-form @submit.native.prevent="searchData" label-width="90px" size="small">
            <el-row :gutter="16">
              <el-col :span="6">
                <el-form-item label="订单批号">
                  <el-input v-model="filters.订单批号" placeholder="支持模糊搜索" clearable />
                </el-form-item>
              </el-col>
              <el-col :span="6">
                <el-form-item label="料品编码">
                  <el-input v-model="filters.料品编码" placeholder="支持模糊搜索" clearable />
                </el-form-item>
              </el-col>
              <el-col :span="6">
                <el-form-item label="料品名称">
                  <el-select v-model="filters.料品名称" placeholder="全部" filterable clearable>
                    <el-option v-for="o in options.料品名称" :key="o" :label="o" :value="o" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="6">
                <el-form-item label="料品规格">
                  <el-select v-model="filters.料品规格" placeholder="全部" filterable clearable>
                    <el-option v-for="o in options.料品规格" :key="o" :label="o" :value="o" />
                  </el-select>
                </el-form-item>
              </el-col>

              <el-col :span="6">
                <el-form-item label="前工序">
                  <el-select v-model="filters.前工序" placeholder="全部" filterable clearable>
                    <el-option v-for="o in options.前工序" :key="o" :label="o" :value="o" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="6">
                <el-form-item label="本工序">
                  <el-select v-model="filters.本工序" placeholder="全部" filterable clearable>
                    <el-option v-for="o in options.本工序" :key="o" :label="o" :value="o" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="6">
                <el-form-item label="异常车间">
                  <el-select v-model="filters.异常车间" placeholder="全部" filterable clearable>
                    <el-option v-for="o in options.异常车间" :key="o" :label="o" :value="o" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="确定交期">
                  <el-date-picker
                    v-model="deliveryRange"
                    type="daterange"
                    range-separator="至"
                    start-placeholder="开始日期"
                    end-placeholder="结束日期"
                    value-format="yyyy-MM-dd"
                    style="width: 100%"
                  />
                </el-form-item>
              </el-col>
            </el-row>
            <div class="form-actions">
              <el-button type="info" icon="el-icon-data-analysis" @click="openStats">查看统计</el-button>
              <el-button type="warning" :loading="generating" @click="regenerate">
                {{ generating ? '生成中...' : '重新生成数据' }}
              </el-button>
              <el-button type="primary" :loading="loading" @click="searchData">查询</el-button>
              <el-button @click="resetFilters">重置</el-button>
              <el-button type="success" :loading="exporting" @click="exportExcel">
                {{ exporting ? '导出中...' : '导出Excel' }}
              </el-button>
            </div>
          </el-form>
        </div>
      </div>

      <!-- 数据表格 -->
      <div
        class="el-card is-always-shadow table-card"
        v-loading="loading || generating"
        :element-loading-text="generating ? '数据正在生成，请稍候...' : '加载中...'"
      >
        <div class="el-card__body">
          <div v-if="generating" class="generating-hint">
            <i class="el-icon-loading"></i>
            <span>数据正在生成，请稍候（约 1-2 分钟）...</span>
            <span class="hint-file" v-if="fileName">当前展示：{{ fileName }}</span>
          </div>
          <div class="summary-row" v-else>
            <span>共 <b>{{ total }}</b> 条记录</span>
            <span class="gen-time" v-if="generatedAt">数据生成时间：{{ generatedAt }}</span>
          </div>
          <el-table
            :data="rows"
            border
            stripe
            size="small"
            style="width: 100%"
            :header-cell-style="{ background: '#eef1f6', color: '#606266' }"
            @sort-change="handleSortChange"
          >
            <el-table-column type="index" label="序号" width="60" align="center" :index="indexMethod" />
            <el-table-column prop="订单批号" label="订单批号" min-width="150" show-overflow-tooltip sortable="custom" />
            <el-table-column prop="确定交期" label="确定交期" width="105" align="center" sortable="custom" />
            <el-table-column prop="料品编码" label="料品编码" min-width="160" show-overflow-tooltip sortable="custom" />
            <el-table-column prop="料品名称" label="料品名称" min-width="110" show-overflow-tooltip sortable="custom" />
            <el-table-column prop="料品规格" label="料品规格" min-width="190" show-overflow-tooltip sortable="custom" />
            <el-table-column prop="工序数" label="工序数" width="110" align="center" sortable="custom">
              <template #default="s">{{ s.row.工序数 || '-' }}</template>
            </el-table-column>
            <el-table-column prop="已报工工序数" label="已报工工序数" width="140" align="center" sortable="custom">
              <template #default="s">{{ s.row.已报工工序数 || '-' }}</template>
            </el-table-column>
            <el-table-column prop="前工序" label="前工序" min-width="180" show-overflow-tooltip sortable="custom">
              <template #default="s">{{ s.row.前工序 || '-' }}</template>
            </el-table-column>
            <el-table-column prop="本工序" label="本工序" min-width="180" show-overflow-tooltip sortable="custom" />
            <el-table-column prop="异常原因" label="异常原因" min-width="170" show-overflow-tooltip sortable="custom" />
            <el-table-column prop="差值" label="差值" width="130" align="center" sortable="custom">
              <template #default="s">{{ s.row.差值 || '-' }}</template>
            </el-table-column>
            <el-table-column prop="异常车间" label="异常车间" min-width="140" show-overflow-tooltip sortable="custom" />
            <el-table-column prop="备注" label="备注" min-width="200" show-overflow-tooltip sortable="custom" />
          </el-table>

          <div class="pagination-row">
            <el-pagination
              background
              small
              layout="total, sizes, prev, pager, next, jumper"
              :total="total"
              :current-page="page"
              :page-sizes="[50, 100, 200, 500]"
              :page-size="pageSize"
              @size-change="handleSizeChange"
              @current-change="handlePageChange"
            />
          </div>
        </div>
      </div>
    </div>

    <!-- 查看统计弹窗：3 个分页对应 3 个 sheet -->
    <el-dialog
      title="查看统计"
      :visible.sync="statsVisible"
      width="1000px"
      top="6vh"
      append-to-body
    >
      <el-tabs v-model="statsTab" @tab-click="handleStatsTabChange">
        <el-tab-pane
          v-for="t in statsTabs"
          :key="t.type"
          :label="t.title"
          :name="t.type"
        />
      </el-tabs>

      <div class="stats-meta" v-if="statsFile">
        数据来源：{{ statsFile }}
        <span v-if="statsGeneratedAt">（生成于 {{ statsGeneratedAt }}）</span>
      </div>

      <!-- 筛选：车间 / 前工序 / 工序 -->
      <div class="stats-filters">
        <el-form @submit.native.prevent="searchStats" size="small" label-width="70px">
          <el-row :gutter="12">
            <el-col :span="8">
              <el-form-item label="车间">
                <el-select v-model="statsFilters.车间" placeholder="全部" filterable clearable style="width: 100%">
                  <el-option v-for="o in statsOptions.车间" :key="o" :label="o" :value="o" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="前工序">
                <el-select v-model="statsFilters.前工序" placeholder="全部" filterable clearable style="width: 100%">
                  <el-option v-for="o in statsOptions.前工序" :key="o" :label="o" :value="o" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="工序">
                <el-select v-model="statsFilters.工序" placeholder="全部" filterable clearable style="width: 100%">
                  <el-option v-for="o in statsOptions.工序" :key="o" :label="o" :value="o" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>
          <div class="stats-filter-actions">
            <el-button type="primary" size="mini" :loading="statsLoading" @click="searchStats">查询</el-button>
            <el-button size="mini" @click="resetStatsFilters">重置</el-button>
          </div>
        </el-form>
      </div>

      <el-table
        :data="statsRows"
        v-loading="statsLoading"
        border
        stripe
        size="small"
        max-height="380"
        style="width: 100%"
        :header-cell-style="{ background: '#eef1f6', color: '#606266' }"
        @sort-change="handleStatsSortChange"
      >
        <el-table-column type="index" label="序号" width="60" align="center" :index="statsIndexMethod" />
        <el-table-column prop="车间" label="车间" min-width="130" show-overflow-tooltip sortable="custom" />
        <el-table-column prop="前工序" label="前工序" min-width="150" show-overflow-tooltip sortable="custom">
          <template #default="s">{{ s.row.前工序 || '-' }}</template>
        </el-table-column>
        <el-table-column prop="工序" label="工序" min-width="130" show-overflow-tooltip sortable="custom">
          <template #default="s">{{ s.row.工序 || '-' }}</template>
        </el-table-column>
        <el-table-column prop="工单数量" label="工单数量" width="110" align="center" sortable="custom">
          <template #default="s">{{ statCell(s.row.工单数量) }}</template>
        </el-table-column>
        <el-table-column prop="计划产量汇总" label="计划产量汇总" width="130" align="center" sortable="custom">
          <template #default="s">{{ statCell(s.row.计划产量汇总) }}</template>
        </el-table-column>
      </el-table>

      <div class="stats-pagination">
        <el-pagination
          background
          small
          layout="total, sizes, prev, pager, next"
          :total="statsTotal"
          :current-page="statsPage"
          :page-sizes="[50, 100, 200]"
          :page-size="statsPageSize"
          @size-change="handleStatsSizeChange"
          @current-change="handleStatsPageChange"
        />
      </div>

      <div slot="footer">
        <el-button type="primary" :loading="statsExporting" @click="exportStats">导出当前筛选结果</el-button>
        <el-button @click="statsVisible = false">关闭</el-button>
      </div>
    </el-dialog>
  </Layout>
</template>

<script>
import axios from 'axios'
import Layout from '@/components/Layout.vue'

// 路由 -> 后端异常类型 + 页面标题
const TYPE_CONFIG = {
  deliveredNotReported: { type: 'delivered', title: '已落货未完成' },
  timeEarly: { type: 'timeEarly', title: '本工序报工时间早于前工序' },
  qtyMore: { type: 'qtyMore', title: '本工序报工数量多于前工序' }
}

const TEXT_KEYS = ['订单批号', '料品编码', '料品名称', '料品规格', '前工序', '本工序', '异常车间']

export default {
  name: 'ProcessReportException',
  components: { Layout },
  data() {
    return {
      sidebarMenus: [],
      breadcrumbItems: [],
      rows: [],
      total: 0,
      page: 1,
      pageSize: 50,
      loading: false,
      generating: false,
      sortProp: '',
      sortOrder: '',
      exporting: false,
      loaded: false,
      pollTimer: null,
      fileName: '',
      generatedAt: '',
      options: { 料品名称: [], 料品规格: [], 前工序: [], 本工序: [], 异常车间: [] },
      filters: {
        订单批号: '', 料品编码: '', 料品名称: '', 料品规格: '',
        前工序: '', 本工序: '', 异常车间: ''
      },
      deliveryRange: [],
      statsVisible: false,
      statsLoading: false,
      statsExporting: false,
      statsTab: 'timeEarly',
      statsRows: [],
      statsTotal: 0,
      statsPage: 1,
      statsPageSize: 50,
      statsFile: '',
      statsGeneratedAt: '',
      statsSortProp: '',
      statsSortOrder: '',
      statsFilters: { 车间: '', 前工序: '', 工序: '' },
      statsOptions: { 车间: [], 前工序: [], 工序: [] }
    }
  },
  computed: {
    routeKey() {
      // 路径形如 /processReportException/timeEarly，取最后一段作为 key
      return this.$route.path.split('/').filter(Boolean).pop() || ''
    },
    exceptionType() {
      return (TYPE_CONFIG[this.routeKey] || TYPE_CONFIG.deliveredNotReported).type
    },
    pageTitle() {
      return (TYPE_CONFIG[this.routeKey] || TYPE_CONFIG.deliveredNotReported).title
    },
    // 统计弹窗的 3 个分页，默认选中当前页面对应的分页
    statsTabs() {
      return [
        { type: 'timeEarly', title: '本工序报工时间早于前工序' },
        { type: 'qtyMore', title: '本工序报工数量多于前工序' },
        { type: 'delivered', title: '已落货未完成' }
      ]
    }
  },
  watch: {
    $route() {
      this.init()
    }
  },
  created() {
    this.$root.$on('sidebar-Menus-Updated', this.onMenusUpdated)
  },
  mounted() {
    this.init()
  },
  beforeDestroy() {
    this.$root.$off('sidebar-Menus-Updated', this.onMenusUpdated)
    if (this.pollTimer) clearInterval(this.pollTimer)
  },
  methods: {
    onMenusUpdated(menus) {
      this.sidebarMenus = menus
      this.generateBreadcrumb(this.$route.path)
    },
    init() {
      this.resetFilters()
      this.sortProp = ''
      this.sortOrder = ''
      this.page = 1
      // 进入子页面只加载 output 里最新的 Excel 数据，不触发 exe
      this.loadStatus()
      this.loadOptions()
      this.loadData()
    },
    generateBreadcrumb(path) {
      const fallback = ['报表页面', '报工', '车间报工异常统计', this.pageTitle]
      try {
        const found = []
        const walk = (list, trail) => {
          for (const m of list || []) {
            if (m.path === path) {
              found.push(...trail, m.name)
              return true
            }
            if (m.children && walk(m.children, [...trail, m.name])) return true
          }
          return false
        }
        walk(this.sidebarMenus, [])
        this.breadcrumbItems = found.length ? found : fallback
      } catch (e) {
        this.breadcrumbItems = fallback
      }
    },
    indexMethod(index) {
      return (this.page - 1) * this.pageSize + index + 1
    },
    async loadStatus() {
      try {
        const res = await axios.get('/api/processReportException/status')
        if (res.data?.status === 'success') {
          const d = res.data.data
          this.fileName = d.latest_file || ''
          this.generatedAt = d.latest_file_time || ''
          if (!d.exe_ready) {
            this.$message.warning('未找到报表程序，请确认 exe 文件存在')
          }
        }
      } catch (e) {
        console.error('loadStatus error:', e)
      }
    },
    async loadOptions() {
      try {
        const res = await axios.get('/api/processReportException/options', {
          params: { 异常类型: this.exceptionType }
        })
        if (res.data?.status === 'success') {
          const d = res.data.data || {}
          this.options = {
            料品名称: d['料品名称'] || [],
            料品规格: d['料品规格'] || [],
            前工序: d['前工序'] || [],
            本工序: d['本工序'] || [],
            异常车间: d['异常车间'] || []
          }
        }
      } catch (e) {
        console.error('loadOptions error:', e)
      }
    },
    // 只有点击【重新生成数据】按钮才触发 exe（force 强制刷新，忽略冷却期）
    async regenerate() {
      try {
        this.generating = true
        const res = await axios.post('/api/processReportException/run', null, {
          params: { force: true }
        })
        const st = res.data?.status
        if (st === 'started') {
          this.$message.success('已开始生成，约需 1-2 分钟')
          this.pollRunStatus()
        } else if (st === 'running') {
          this.$message.info('报表正在生成中，请稍候')
          this.pollRunStatus()
        } else {
          this.generating = false
          this.$message.info(res.data?.message || '数据已是最新')
          this.loadStatus()
          this.loadOptions()
          this.loadData()
        }
      } catch (e) {
        this.generating = false
        const msg = e?.response?.data?.detail || e.message || '未知错误'
        this.$message.error('触发生成失败：' + msg)
      }
    },
    pollRunStatus() {
      if (this.pollTimer) clearInterval(this.pollTimer)
      this.pollTimer = setInterval(async () => {
        try {
          const res = await axios.get('/api/processReportException/run-status')
          const d = res.data?.data || {}
          if (d.running) return
          clearInterval(this.pollTimer)
          this.pollTimer = null
          this.generating = false
          if (d.error) {
            this.$message.error('生成失败：' + d.error)
          } else if (d.file) {
            this.$message.success('数据已更新')
          }
          // 无论成功失败都刷新展示
          this.loadStatus()
          this.loadOptions()
          this.loadData()
        } catch (e) {
          clearInterval(this.pollTimer)
          this.pollTimer = null
          this.generating = false
        }
      }, 5000)
    },
    buildParams() {
      const params = {
        异常类型: this.exceptionType,
        page: this.page,
        page_size: this.pageSize
      }
      if (this.sortProp && this.sortOrder) {
        params.排序列 = this.sortProp
        params.排序方向 = this.sortOrder
      }
      TEXT_KEYS.forEach(k => {
        if (this.filters[k]) params[k] = this.filters[k]
      })
      if (this.deliveryRange && this.deliveryRange.length === 2) {
        params.交期开始 = this.deliveryRange[0]
        params.交期结束 = this.deliveryRange[1]
      }
      return params
    },
    async loadData() {
      this.loading = true
      try {
        const res = await axios.get('/api/processReportException/query', { params: this.buildParams() })
        if (res.data?.status === 'empty') {
          this.rows = []
          this.total = 0
          this.loaded = true
          this.$message.info(res.data.message || '暂无数据')
          return
        }
        this.rows = res.data?.data?.rows || []
        this.total = res.data?.data?.total || 0
        this.fileName = res.data.file || this.fileName
        this.generatedAt = res.data.generated_at || this.generatedAt
        this.loaded = true
      } catch (e) {
        const msg = e?.response?.data?.detail || e.message || '未知错误'
        this.$message.error('查询失败：' + msg)
      } finally {
        this.loading = false
      }
    },
    // 列排序：点击表头切换 升序->降序->取消，回到第 1 页重新查询
    handleSortChange({ prop, order }) {
      this.sortProp = order ? prop : ''
      this.sortOrder = order || ''
      this.page = 1
      this.loadData()
    },
    searchData() {
      this.page = 1
      this.loadData()
    },
    resetFilters() {
      TEXT_KEYS.forEach(k => { this.filters[k] = '' })
      this.deliveryRange = []
      this.page = 1
    },
    handlePageChange(p) {
      this.page = p
      this.loadData()
    },
    handleSizeChange(s) {
      this.pageSize = s
      this.page = 1
      this.loadData()
    },
    // ---- 查看统计 ----
    openStats() {
      // 默认停在当前页面对应的分页
      const cur = TYPE_CONFIG[this.routeKey]
      this.statsTab = cur ? cur.type : 'timeEarly'
      this.resetStatsState()
      this.statsVisible = true
      this.loadStats()
      this.loadStatsOptions()
    },
    // 打开弹窗 / 关闭弹窗时重置分页、筛选、排序
    resetStatsState() {
      this.statsPage = 1
      this.statsPageSize = 50
      this.statsSortProp = ''
      this.statsSortOrder = ''
      this.statsFilters = { 车间: '', 前工序: '', 工序: '' }
      this.statsRows = []
      this.statsTotal = 0
    },
    resetStatsFilters() {
      this.statsFilters = { 车间: '', 前工序: '', 工序: '' }
      this.searchStats()
    },
    searchStats() {
      this.statsPage = 1
      this.loadStats()
    },
    // 切分页：下拉选项按 sheet 重新加载，筛选与排序清空
    handleStatsTabChange() {
      this.resetStatsState()
      this.loadStatsOptions()
      this.loadStats()
    },
    // 列排序：升序 -> 降序 -> 取消，回到第 1 页重新查询
    handleStatsSortChange({ prop, order }) {
      this.statsSortProp = order ? prop : ''
      this.statsSortOrder = order || ''
      this.statsPage = 1
      this.loadStats()
    },
    buildStatsParams() {
      const params = {
        异常类型: this.statsTab,
        page: this.statsPage,
        page_size: this.statsPageSize
      }
      if (this.statsSortProp && this.statsSortOrder) {
        params.排序列 = this.statsSortProp
        params.排序方向 = this.statsSortOrder
      }
      Object.keys(this.statsFilters).forEach(k => {
        if (this.statsFilters[k]) params[k] = this.statsFilters[k]
      })
      return params
    },
    async loadStatsOptions() {
      try {
        const res = await axios.get('/api/processReportException/stats-options', {
          params: { 异常类型: this.statsTab }
        })
        const d = res.data?.data || {}
        this.statsOptions = {
          车间: d['车间'] || [],
          前工序: d['前工序'] || [],
          工序: d['工序'] || []
        }
      } catch (e) {
        console.error('loadStatsOptions error:', e)
      }
    },
    async loadStats() {
      this.statsLoading = true
      try {
        const res = await axios.get('/api/processReportException/stats', {
          params: this.buildStatsParams()
        })
        if (res.data?.status === 'empty') {
          this.statsRows = []
          this.statsTotal = 0
          this.statsFile = res.data.file || ''
          this.$message.info(res.data.message || '暂无数据')
          return
        }
        this.statsRows = res.data?.data?.rows || []
        this.statsTotal = res.data?.data?.total || 0
        this.statsFile = res.data.file || ''
        this.statsGeneratedAt = res.data.generated_at || ''
      } catch (e) {
        const msg = e?.response?.data?.detail || e.message || '未知错误'
        this.$message.error('加载统计失败：' + msg)
      } finally {
        this.statsLoading = false
      }
    },
    statsIndexMethod(index) {
      return (this.statsPage - 1) * this.statsPageSize + index + 1
    },
    // 统计表格单元格：空值统一显示 '-'（Vue 2 模板不支持 ?? 运算符）
    statCell(v) {
      return v === null || v === undefined || v === '' ? '-' : v
    },
    handleStatsPageChange(p) {
      this.statsPage = p
      this.loadStats()
    },
    handleStatsSizeChange(sz) {
      this.statsPageSize = sz
      this.statsPage = 1
      this.loadStats()
    },
    async exportStats() {
      this.statsExporting = true
      try {
        const XLSX = await import('xlsx')
        // 导出全部筛选结果：用大 page_size 一次拉完（后端上限 500/页，故循环翻页）
        const size = 500
        const base = this.buildStatsParams()
        delete base.page
        delete base.page_size
        let page = 1
        let rows = []
        let total = 0
        while (true) {
          const res = await axios.get('/api/processReportException/stats', {
            params: { ...base, page, page_size: size }
          })
          if (res.data?.status === 'empty') break
          const chunk = res.data?.data?.rows || []
          total = res.data?.data?.total || 0
          rows = rows.concat(chunk)
          if (rows.length >= total || !chunk.length) break
          page += 1
        }
        if (!rows.length) {
          this.$message.warning('没有可导出的数据')
          return
        }
        const cols = ['车间', '前工序', '工序', '工单数量', '计划产量汇总']
        const data = rows.map(r => cols.map(c => (r[c] === null || r[c] === undefined ? '' : r[c])))
        const tabTitle = (this.statsTabs.find(t => t.type === this.statsTab) || {}).title || '统计'
        const ws = XLSX.utils.aoa_to_sheet([cols, ...data])
        const wb = XLSX.utils.book_new()
        XLSX.utils.book_append_sheet(wb, ws, tabTitle.slice(0, 31))
        XLSX.writeFile(wb, `${tabTitle}_${new Date().toISOString().slice(0, 10)}.xlsx`)
        this.$message.success(`已导出 ${rows.length} 条`)
      } catch (e) {
        this.$message.error('导出失败：' + (e.message || '未知错误'))
      } finally {
        this.statsExporting = false
      }
    },
    async exportExcel() {
      this.exporting = true
      try {
        const XLSX = await import('xlsx')
        // 走专用导出接口，不受 query 接口 500 条分页上限限制
        const params = this.buildParams()
        const res = await axios.get('/api/processReportException/export', { params })
        const rows = res.data?.data?.rows || []
        if (!rows.length) {
          this.$message.warning('没有可导出的数据')
          return
        }
        const cols = [
          '订单批号', '确定交期', '料品编码', '料品名称', '料品规格',
          '工序数', '已报工工序数', '前工序', '本工序',
          '异常原因', '差值', '异常车间', '备注'
        ]
        const data = rows.map(r => cols.map(c => (r[c] === null ? '' : r[c])))
        const ws = XLSX.utils.aoa_to_sheet([cols, ...data])
        const wb = XLSX.utils.book_new()
        XLSX.utils.book_append_sheet(wb, ws, '异常汇总')
        XLSX.writeFile(wb, `${this.pageTitle}_${new Date().toISOString().slice(0, 10)}.xlsx`)
        this.$message.success('导出成功')
      } catch (e) {
        this.$message.error('导出失败：' + (e.message || '未知错误'))
      } finally {
        this.exporting = false
      }
    }
  }
}
</script>

<style scoped>
.report-container {
  padding: 16px;
}

.mb-4 {
  margin-bottom: 16px;
}

.generating-hint {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  flex-wrap: wrap;
  padding: 10px 0;
  margin-bottom: 6px;
  font-size: 14px;
  color: #409eff;
  font-weight: 500;
}

.hint-file {
  font-size: 12px;
  color: #909399;
  font-weight: normal;
}

.form-actions {
  padding-left: 90px;
}

.summary-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 10px;
  font-size: 13px;
  color: #606266;
}

.gen-time {
  font-size: 12px;
  color: #909399;
}

.pagination-row {
  margin-top: 12px;
  text-align: right;
}

.stats-meta {
  margin-bottom: 10px;
  font-size: 12px;
  color: #909399;
}

.stats-filters {
  padding: 10px 10px 0;
  margin-bottom: 8px;
  background: #f7f9fc;
  border-radius: 4px;
}

.stats-filters .el-form-item {
  margin-bottom: 10px;
}

.stats-filter-actions {
  padding: 0 0 10px 70px;
}

.stats-pagination {
  margin-top: 12px;
  text-align: right;
}
</style>