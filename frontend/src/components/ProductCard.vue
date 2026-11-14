<script setup>
defineProps({
  product: {
    type: Object,
    required: true,
  },
})
</script>

<template>
  <router-link :to="`/products/${product.id}`" class="product-card" :aria-label="product.name">
    <div class="product-media">
      <img :src="product.image" :alt="product.name" loading="lazy" />
      <span v-if="product.badge" class="product-badge">{{ product.badge }}</span>
    </div>
    <div class="product-info">
      <p class="product-category">{{ product.category }}</p>
      <h3>{{ product.name }}</h3>
      <p class="product-subtitle">{{ product.subtitle }}</p>
      <div class="product-meta">
        <span class="price">¥ {{ product.priceText }}</span>
        <span class="swatches" aria-hidden="true">
          <i
            v-for="(color, index) in product.colors"
            :key="index"
            :style="{ backgroundColor: color }"
          ></i>
        </span>
      </div>
    </div>
  </router-link>
</template>

<style scoped>
.product-card {
  display: block;
  min-width: 0;
}

.product-media {
  position: relative;
  overflow: hidden;
  aspect-ratio: 4 / 5;
  background: var(--paper-deep);
}

.product-media img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 700ms cubic-bezier(0.22, 1, 0.36, 1);
}

.product-card:hover .product-media img {
  transform: scale(1.035);
}

.product-badge {
  position: absolute;
  top: 14px;
  left: 14px;
  padding: 4px 9px;
  border: 1px dashed rgba(32, 36, 31, 0.28);
  background: rgba(255, 252, 246, 0.9);
  color: var(--ink);
  font-size: 11px;
  letter-spacing: 0.1em;
}

.product-info {
  padding: 16px 2px 0;
}

.product-category {
  margin: 0 0 6px;
  color: var(--ink-soft);
  font-size: 11px;
  letter-spacing: 0.12em;
}

.product-info h3 {
  font-family: var(--font-sans);
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.product-subtitle {
  margin: 5px 0 12px;
  color: var(--ink-soft);
  font-size: 12px;
  line-height: 1.6;
}

.product-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--line);
}

.price {
  font-size: 14px;
  font-weight: 600;
}

.swatches {
  display: inline-flex;
  gap: 5px;
}

.swatches i {
  width: 10px;
  height: 10px;
  border: 1px solid rgba(32, 36, 31, 0.18);
  border-radius: 50%;
}
</style>
