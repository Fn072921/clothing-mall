import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import {
  addToCart as addToCartApi,
  deleteCartItem,
  getCart,
  updateCartChecked,
  updateCartItem,
} from '@/api/cart'

export const useCartStore = defineStore('cart', () => {
  const items = ref([])
  const loading = ref(false)

  const validItems = computed(() => items.value.filter((item) => !item.invalid))
  const selectedItems = computed(() =>
    validItems.value.filter((item) => item.checked === 1),
  )
  const count = computed(() =>
    items.value.reduce((total, item) => total + (item.quantity || 0), 0),
  )
  const selectedCount = computed(() =>
    selectedItems.value.reduce((total, item) => total + item.quantity, 0),
  )
  const totalAmount = computed(() =>
    selectedItems.value.reduce((total, item) => total + Number(item.subtotal || 0), 0),
  )
  const allChecked = computed(
    () =>
      validItems.value.length > 0 &&
      validItems.value.every((item) => item.checked === 1),
  )

  async function fetchCart() {
    loading.value = true
    try {
      items.value = await getCart()
    } finally {
      loading.value = false
    }
  }

  async function add(skuId, quantity) {
    await addToCartApi({ skuId, quantity })
    await fetchCart()
  }

  async function updateQuantity(id, quantity) {
    await updateCartItem(id, { quantity })
    await fetchCart()
  }

  async function toggleChecked(id, checked) {
    await updateCartItem(id, { checked: checked ? 1 : 0 })
    await fetchCart()
  }

  async function checkAll(checked) {
    const ids = validItems.value.map((item) => item.id)
    if (!ids.length) {
      return
    }
    await updateCartChecked({ ids, checked: checked ? 1 : 0 })
    await fetchCart()
  }

  async function remove(id) {
    await deleteCartItem(id)
    await fetchCart()
  }

  function clear() {
    items.value = []
  }

  return {
    items,
    loading,
    validItems,
    selectedItems,
    count,
    selectedCount,
    totalAmount,
    allChecked,
    fetchCart,
    add,
    updateQuantity,
    toggleChecked,
    checkAll,
    remove,
    clear,
  }
})
