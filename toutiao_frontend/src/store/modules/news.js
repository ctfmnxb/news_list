import { defineStore } from 'pinia'
import axios from 'axios'
import { apiConfig } from '../../config/api'

const PAGE_SIZE = 10

// 把 "2024-01-01T08:00:00" 这类时间统一显示成 "2024-01-01 08:00"
function formatTime(value) {
  if (!value) return ''
  return String(value).replace('T', ' ').slice(0, 16)
}

// 后端返回的是下划线字段，统一转成组件使用的驼峰字段
function normalizeNews(raw) {
  if (!raw) return raw
  return {
    id: raw.id,
    title: raw.title,
    description: raw.description,
    content: raw.content,
    image: raw.image,
    author: raw.author,
    publishTime: formatTime(raw.publishTime ?? raw.publish_time),
    categoryId: raw.categoryId ?? raw.category_id,
    views: raw.views ?? 0
  }
}

// 请求序号：切换分类或下拉刷新时丢弃旧的、迟到的响应
let listRequestSeq = 0

export const useNewsStore = defineStore('news', {
  state: () => ({
    newsList: [],
    newsDetail: {},
    categories: [],
    currentCategory: 1,
    loading: false,
    refreshing: false,
    finished: false,
    categoriesLoading: false,
    loadError: ''
  }),

  actions: {
    // 获取新闻分类
    async getCategories() {
      if (this.categoriesLoading) return

      this.categoriesLoading = true

      try {
        const response = await axios.get(`${apiConfig.baseURL}/api/news/categories`, {
          timeout: 10000
        })

        if (response.data && response.data.code === 200 && Array.isArray(response.data.data)) {
          this.categories = [...response.data.data, { id: 10, name: '更多' }]
        }
      } catch (error) {
        console.error('获取新闻分类失败:', error)
        // 接口失败时使用默认分类，保证页面仍然可用
        this.categories = [
          { id: 1, name: '头条' },
          { id: 2, name: '社会' },
          { id: 3, name: '国内' },
          { id: 4, name: '国际' },
          { id: 5, name: '娱乐' },
          { id: 6, name: '体育' },
          { id: 7, name: '科技' },
          { id: 8, name: '财经' },
          { id: 10, name: '更多' }
        ]
      } finally {
        this.categoriesLoading = false
      }
    },

    // 切换新闻分类
    changeCategory(categoryId) {
      const id = Number(categoryId)
      if (!id) return

      // 已经在该分类且列表已有数据，就不重复请求
      if (id === this.currentCategory && this.newsList.length > 0) return

      this.currentCategory = id
      this.newsList = []
      this.finished = false
      this.loadError = ''
      return this.getNewsList(true)
    },

    // 获取新闻列表
    async getNewsList(isRefresh = false) {
      // 注意：van-list 触发 load 之前会先把 loading 置为 true（v-model:loading），
      // 所以这里不能用 this.loading 当并发锁，否则会永远卡在“加载中”。
      // 并发/过期请求用下面的 seq 区分，最后一次请求的结果才算数。
      const seq = ++listRequestSeq

      if (isRefresh) {
        this.refreshing = true
        this.newsList = []
        this.finished = false
      }

      this.loadError = ''
      this.loading = true

      try {
        const params = {
          categoryId: this.currentCategory,
          page: isRefresh ? 1 : Math.ceil(this.newsList.length / PAGE_SIZE) + 1,
          pageSize: PAGE_SIZE
        }

        const response = await axios.get(`${apiConfig.baseURL}/api/news/list`, {
          params,
          timeout: 10000
        })

        // 期间又切换了分类/刷新过，丢弃这次结果
        if (seq !== listRequestSeq) return

        if (!response.data || response.data.code !== 200) {
          throw new Error(response.data?.msg || '接口返回异常')
        }

        const payload = response.data.data || {}
        // 后端字段名是 List（大写），这里两种写法都兼容
        const newsData = (payload.List || payload.list || []).map(normalizeNews)
        const hasMore =
          typeof payload.hasMore === 'boolean'
            ? payload.hasMore
            : newsData.length >= PAGE_SIZE

        this.newsList = isRefresh ? newsData : [...this.newsList, ...newsData]
        this.finished = !hasMore || newsData.length === 0
      } catch (error) {
        if (seq !== listRequestSeq) return
        console.error('获取新闻列表失败:', error)
        this.loadError = error?.message || '获取新闻列表失败'
        // 出错时必须结束加载，否则 van-list 会不停重试、接口被刷爆
        this.finished = true
      } finally {
        if (seq === listRequestSeq) {
          this.loading = false
          this.refreshing = false
        }
      }
    },

    // 获取新闻详情
    async getNewsDetail(id) {
      this.newsDetail = {}
      try {
        const response = await axios.get(`${apiConfig.baseURL}/api/news/detail?id=${id}`, {
          timeout: 10000
        })

        if (response.data && response.data.code === 200 && response.data.data) {
          const detail = normalizeNews(response.data.data)
          detail.relatedNews = (response.data.data.relatedNews || []).map(normalizeNews)
          this.newsDetail = detail
        } else {
          this.newsDetail = {}
        }
      } catch (error) {
        console.error('获取新闻详情失败:', error)
        this.newsDetail = {}
      }
    },

    // 获取分类名称
    getCategoryName(categoryId) {
      const category = this.categories.find(item => item.id === categoryId)
      return category ? category.name : '未知'
    }
  }
})
