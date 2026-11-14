<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import ProductCard from '@/components/ProductCard.vue'
import { demoProducts } from '@/data/demoProducts'
import { getProducts } from '@/api/product'
import { toProductCard } from '@/utils/format'

const router = useRouter()
const products = ref([...demoProducts])
const loading = ref(true)
const heroProducts = computed(() => products.value.slice(0, 3))

async function fetchProducts() {
  loading.value = true
  try {
    const data = await getProducts({ pageNum: 1, pageSize: 6, sortBy: 'default' })
    const list = (data.list || []).map(toProductCard)
    products.value = list.length ? list : demoProducts
  } catch {
    products.value = demoProducts
  } finally {
    loading.value = false
  }
}

onMounted(fetchProducts)

const categories = [
  {
    id: 1,
    name: '男装',
    note: '基础款与通勤',
    image: '/images/seed/p2.svg',
  },
  {
    id: 2,
    name: '女装',
    note: '当季新品',
    image: '/images/seed/p4.svg',
  },
  {
    id: 3,
    name: '童装',
    note: '柔软亲肤',
    image: '/images/seed/p6.svg',
  },
]

const principles = [
  {
    title: '面料优先',
    text: '先选舒服的面料，再谈版型。棉、麻、牛仔，每一种都要经得起日常穿着。',
  },
  {
    title: '克制的剪裁',
    text: '不追逐短暂的流行，把肩线、领口和长度调整到更耐看的位置。',
  },
  {
    title: '耐穿的价格',
    text: '让一件衣服被穿得更久，而不是买得更多。简单、耐穿、好搭配。',
  },
]
</script>

<template>
  <div class="home">
    <section class="hero">
      <div class="container hero-grid">
        <div class="hero-copy">
          <p class="kicker">2026 春夏 · 衣序</p>
          <h1>把日常，<br />穿成自己的版型</h1>
          <p class="hero-lede">
            从基础款到当季新品，衣序用克制的剪裁和舒服的面料，陪你过好每一个普通日子。
          </p>
          <div class="hero-actions">
            <el-button type="primary" size="large" @click="router.push('/products')">
              浏览全部商品
            </el-button>
            <router-link to="/products" class="text-link">查看本季精选</router-link>
          </div>
          <div class="hero-tags">
            <span class="tag">棉</span>
            <span class="tag">牛仔</span>
            <span class="tag">碎花</span>
            <span class="tag">亲子</span>
          </div>
        </div>

        <div class="hero-canvas" aria-label="本季精选服装">
          <span class="hero-season">SS / 26</span>
          <figure v-for="(product, index) in heroProducts" :key="product.id" class="hero-card" :class="`card-${index + 1}`">
            <img :src="product.image" :alt="product.name" />
            <figcaption>
              <span>{{ product.name }}</span>
              <span class="price">¥ {{ product.priceText }}</span>
            </figcaption>
          </figure>
        </div>
      </div>
    </section>

    <section class="container category-section">
      <div class="section-heading">
        <div>
          <p class="kicker">按场景逛</p>
          <h2>从一件基础款开始</h2>
        </div>
        <router-link to="/products" class="text-link">查看全部</router-link>
      </div>
      <div class="category-grid">
        <router-link
          v-for="category in categories"
          :key="category.id"
          :to="{ path: '/products', query: { categoryId: category.id } }"
          class="category-card"
        >
          <img :src="category.image" :alt="category.name" loading="lazy" />
          <div class="category-shade"></div>
          <div class="category-text">
            <span class="category-note">{{ category.note }}</span>
            <h3>{{ category.name }}</h3>
            <span class="category-link">进入分类</span>
          </div>
        </router-link>
      </div>
    </section>

    <section class="container featured-section">
      <div class="section-heading">
        <div>
          <p class="kicker">本季精选</p>
          <h2>不用费力搭配的日常单品</h2>
        </div>
        <router-link to="/products" class="text-link">查看全部商品</router-link>
      </div>
      <div class="product-grid" v-loading="loading">
        <ProductCard v-for="product in products" :key="product.id" :product="product" />
      </div>
    </section>

    <section class="philosophy">
      <div class="container philosophy-grid">
        <div class="philosophy-quote">
          <p class="kicker">衣序的坚持</p>
          <h2>衣服不必很多，<br />但每一件都应该被穿很久。</h2>
        </div>
        <div class="principle-list">
          <article v-for="principle in principles" :key="principle.title" class="principle">
            <h3>{{ principle.title }}</h3>
            <p>{{ principle.text }}</p>
          </article>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.hero {
  padding: 72px 0 88px;
  overflow: hidden;
}

.hero-grid {
  display: grid;
  grid-template-columns: 1.04fr 0.96fr;
  gap: 54px;
  align-items: center;
}

.hero-copy {
  animation: rise-in 700ms cubic-bezier(0.22, 1, 0.36, 1) both;
}

.hero-copy h1 {
  max-width: 600px;
  font-size: clamp(44px, 5.8vw, 76px);
  line-height: 1.13;
  letter-spacing: 0.01em;
}

.hero-lede {
  max-width: 440px;
  margin: 24px 0 0;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.9;
}

.hero-actions {
  display: flex;
  align-items: center;
  gap: 22px;
  margin-top: 32px;
}

.hero-actions :deep(.el-button) {
  padding: 0 24px;
  height: 44px;
}

.text-link {
  display: inline-block;
  padding-bottom: 2px;
  border-bottom: 1px solid var(--ink);
  font-size: 13px;
  color: var(--ink);
  transition: color 200ms ease;
}

.text-link:hover {
  color: var(--forest);
  border-color: var(--forest);
}

.hero-tags {
  display: flex;
  gap: 8px;
  margin-top: 36px;
}

.hero-canvas {
  position: relative;
  min-height: 540px;
  animation: fade-in 900ms 120ms ease both;
}

.hero-season {
  position: absolute;
  top: 44%;
  right: -18px;
  writing-mode: vertical-rl;
  color: var(--ink-soft);
  font-size: 10px;
  letter-spacing: 0.3em;
}

.hero-card {
  position: absolute;
  width: 55%;
  margin: 0;
  padding: 10px 10px 14px;
  border: 1px solid var(--line);
  background: var(--white);
  box-shadow: var(--shadow-soft);
}

.hero-card img {
  width: 100%;
  aspect-ratio: 4 / 5;
  object-fit: cover;
}

.hero-card figcaption {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  padding: 10px 2px 0;
  font-size: 11px;
}

.hero-card figcaption span:first-child {
  color: var(--ink-soft);
}

.card-1 {
  top: 48px;
  left: 0;
  z-index: 1;
  transform: rotate(-6deg);
}

.card-2 {
  top: 0;
  right: 0;
  z-index: 2;
  width: 50%;
  transform: rotate(4deg);
}

.card-3 {
  right: 14%;
  bottom: 0;
  z-index: 3;
  width: 48%;
  transform: rotate(-1.5deg);
}

.category-section,
.featured-section {
  padding-top: 42px;
}

.section-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 32px;
}

.section-heading h2 {
  font-size: clamp(28px, 3.2vw, 40px);
}

.category-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 18px;
}

.category-card {
  position: relative;
  display: flex;
  align-items: flex-end;
  min-height: 280px;
  padding: 26px;
  overflow: hidden;
  border: 1px solid var(--line);
  color: var(--paper);
}

.category-card img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 700ms cubic-bezier(0.22, 1, 0.36, 1);
}

.category-card:hover img {
  transform: scale(1.04);
}

.category-shade {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, rgba(32, 36, 31, 0.04) 20%, rgba(32, 36, 31, 0.68) 100%);
}

.category-text {
  position: relative;
  z-index: 1;
}

.category-note {
  display: block;
  margin-bottom: 6px;
  color: rgba(246, 242, 233, 0.74);
  font-size: 11px;
  letter-spacing: 0.1em;
}

.category-text h3 {
  font-size: 34px;
}

.category-link {
  display: inline-block;
  margin-top: 14px;
  padding-bottom: 2px;
  border-bottom: 1px solid rgba(246, 242, 233, 0.64);
  color: rgba(246, 242, 233, 0.86);
  font-size: 12px;
}

.featured-section {
  padding-top: 92px;
}

.product-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 36px 24px;
}

.philosophy {
  margin-top: 96px;
  padding: 68px 0;
  background: var(--forest-deep);
  color: var(--paper);
}

.philosophy-grid {
  display: grid;
  grid-template-columns: 1.08fr 1.92fr;
  gap: 64px;
  align-items: start;
}

.philosophy .kicker {
  color: rgba(246, 242, 233, 0.55);
}

.philosophy-quote h2 {
  font-size: clamp(26px, 3vw, 38px);
  line-height: 1.5;
}

.principle-list {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 28px;
}

.principle {
  padding-top: 18px;
  border-top: 1px solid rgba(246, 242, 233, 0.24);
}

.principle h3 {
  color: var(--butter);
  font-family: var(--font-serif);
  font-size: 20px;
}

.principle p {
  margin: 12px 0 0;
  color: rgba(246, 242, 233, 0.68);
  font-size: 12px;
  line-height: 1.9;
}

@keyframes rise-in {
  from {
    opacity: 0;
    transform: translateY(18px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes fade-in {
  from {
    opacity: 0;
  }

  to {
    opacity: 1;
  }
}

@media (max-width: 980px) {
  .hero {
    padding: 44px 0 60px;
  }

  .hero-grid {
    grid-template-columns: 1fr;
    gap: 40px;
  }

  .hero-canvas {
    min-height: 430px;
  }

  .hero-season {
    display: none;
  }

  .category-grid {
    grid-template-columns: 1fr;
  }

  .category-card {
    min-height: 220px;
  }

  .product-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .philosophy-grid {
    grid-template-columns: 1fr;
    gap: 36px;
  }

  .principle-list {
    grid-template-columns: 1fr;
    gap: 22px;
  }
}

@media (max-width: 560px) {
  .hero-copy h1 {
    font-size: 40px;
  }

  .hero-actions {
    align-items: flex-start;
    flex-direction: column;
    gap: 16px;
  }

  .hero-canvas {
    min-height: 360px;
  }

  .hero-card {
    width: 60%;
  }

  .card-2 {
    width: 54%;
  }

  .card-3 {
    width: 52%;
    right: 4%;
  }

  .product-grid {
    grid-template-columns: 1fr;
  }

  .section-heading {
    align-items: flex-start;
    flex-direction: column;
    gap: 12px;
  }
}
</style>
