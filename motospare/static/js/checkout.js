const accordionItems = document.querySelectorAll('.accordion-item');

accordionItems.forEach(item => {
  const header = item.querySelector('h2');
  header.addEventListener('click', () => {
    item.classList.toggle('active');
  });
});


// Sample cart data (replace with actual data fetching)
const cartData = [
  // { name: "Product 1", image: "product1.jpg", price: 10 },
  // { name: "Product 2", image: "product2.jpg", price: 20 }
];

const cartItemsList = document.getElementById('cart-items');
cartData.forEach(item => {
  const listItem = document.createElement('li');
  listItem.innerHTML = `
    <img src="${item.image}" alt="${item.name}">
    ${item.name} - $${item.price}
  `;
  cartItemsList.appendChild(listItem);
});

//Add more JavaScript to handle form submissions and other interactions as needed.  Remember to replace placeholder data with your actual e-commerce logic.
