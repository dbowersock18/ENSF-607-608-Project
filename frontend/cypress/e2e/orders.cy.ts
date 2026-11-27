import {
  createSeller,
  createBuyer,
  createListing,
  loginAs,
  createReservedOrder,
  completeOrder
} from '../support/commands'

describe('Buyer orders', () => {
  let sellerUsername: string
  let sellerToken: string
  let buyerUsername: string
  let buyerToken: string
  let storeId: number
  let productId: number
  let productName: string

  beforeEach(() => {
    cy.viewport(1440, 900)

    // Prevent requests outside the isolated E2E backend.
    cy.intercept(
      { pathname: '/api/**', middleware: true },
      (req) => {
        if (new URL(req.url).origin !== 'http://127.0.0.1:8001') {
          req.destroy()
          throw new Error(`Unsafe API request blocked: ${req.url}`)
        }
      }
    )

    // Create a seller, store and fresh product.
    createSeller().then((seller) => {
      sellerUsername = seller.username
      sellerToken = seller.token
      storeId = seller.storeId

      createListing(
        seller.token,
        seller.storeId,
        'Tomatoes',
        6.50,
        10
      ).then((product) => {
        productId = product.productId
        productName = product.productName
      })
    })

    // Create a fresh buyer.
    createBuyer().then((buyer) => {
      buyerUsername = buyer.username
      buyerToken = buyer.token
    })
  })

  // E2E-BUYER-001, E2E-05 and E2E-09.
  it('E2E-BUYER-001: purchases a product and verifies the order', () => {
    loginAs(buyerUsername)

    // Verify that the buyer's saved cart has finished loading.
    cy.visit('/cart')
    cy.contains('h2', 'Your cart is empty', {
      timeout: 20000
    }).should('be.visible')

    // Return to the marketplace without reloading the application.
    cy.contains('a', 'Continue shopping').click()
    cy.location('pathname').should('eq', '/')

    // Search for the generated product.
    cy.get('input[type="search"]').type(productName)

    cy.contains('.product h2', productName, {
      timeout: 20000
    })
      .closest('.product')
      .within(() => {
        cy.contains('button', 'Add to cart').click()

        // Verify the product has been added before navigating.
        cy.get('.in-cart').should('have.text', '1')
      })

    // Open the shopping cart.
    cy.get('a.cart[href="/cart"]').click()
    cy.location('pathname').should('eq', '/cart')

    // Verify product, quantity and total.
    cy.contains('.item', productName).should('be.visible')
    cy.get('.qty span').should('have.text', '1')
    cy.get('.summary .total dd').should('have.text', '$6.50')

    // Complete the checkout form.
    cy.get('input[autocomplete="name"]')
      .clear()
      .type(buyerUsername)

    cy.get('input[type="radio"][value="pickup"]').check()

    // E2E-05: Capture inventory before checkout.
    cy.request('http://127.0.0.1:8001/api/products')
      .then(({ body }) => {
        const product = body.find(
          (p: { id: number }) => p.id === productId
        )

        expect(product).to.exist
        expect(Number(product.quantityAvailable)).to.be.at.least(1)

        cy.wrap({
          available: Number(product.quantityAvailable),
          reserved: Number(product.quantityReserved)
        }).as('initialInventory')
      })

    // Monitor the real order submission.
    cy.intercept('POST', '**/api/orders').as('placeOrder')

    cy.contains('button', 'Place order').click()

    cy.wait('@placeOrder').then(({ response }) => {
      expect(response?.statusCode).to.eq(202)

      const orderId = response?.body.orderId
      expect(orderId).to.be.a('number')

      cy.wrap(orderId).as('newOrderId')
    })

    // Verify successful checkout using the actual order ID.
    cy.get('@newOrderId').then((orderId) => {
      cy.get('.success-banner')
        .should('contain.text', `Orders #${orderId} submitted successfully.`)
    })

    cy.contains('h2', 'Your cart is empty').should('be.visible')

    // Open the buyer dashboard.
    cy.visit('/buyer')
    cy.location('pathname').should('eq', '/buyer')
    cy.contains('h2', 'Orders').should('be.visible')

    // Verify the newly created order.
    cy.get('@newOrderId').then((orderId) => {
      cy.contains(
        '.data-table tbody tr td:first-child',
        new RegExp(`^\\s*#${orderId}\\s*$`),
        { timeout: 20000 }
      )
        .closest('tr')
        .within(() => {
          cy.get('.order-item')
            .should('contain.text', productName)

          cy.get('.order-item')
            .should('contain.text', '1 kg')

          cy.get('td.num')
            .should('contain.text', '$6.50')

          cy.get('.status-badge')
            .invoke('text')
            .then((status) => {
              expect(status.trim().toLowerCase())
                .to.be.oneOf(['placed', 'reserved'])
            })
        })
    })

    // E2E-05: Verify inventory reservation.
    cy.get('@initialInventory').then((inventory) => {
      const initial = inventory as unknown as {
        available: number
        reserved: number
      }

      // Retry while RabbitMQ processes the order.
      function verifyInventory(attempts = 20) {
        cy.request('http://127.0.0.1:8001/api/products')
          .then(({ body }) => {
            const product = body.find(
              (p: { id: number }) => p.id === productId
            )

            expect(product).to.exist

            const available = Number(product.quantityAvailable)
            const reserved = Number(product.quantityReserved)

            if (
              attempts > 1 &&
              (available !== initial.available - 1 ||
                reserved !== initial.reserved + 1)
            ) {
              cy.wait(500)
              verifyInventory(attempts - 1)
              return
            }

            expect(available).to.eq(initial.available - 1)
            expect(reserved).to.eq(initial.reserved + 1)

            expect(available + reserved)
              .to.eq(initial.available + initial.reserved)
          })
      }

      verifyInventory()
    })

    // E2E-09: Verify order persistence after reload.
    cy.intercept('GET', '**/api/orders').as('reloadOrders')

    cy.reload()

    cy.wait('@reloadOrders')
      .its('response.statusCode')
      .should('eq', 200)

    cy.get('@newOrderId').then((orderId) => {
      cy.contains(
        '.data-table tbody tr td:first-child',
        new RegExp(`^\\s*#${orderId}\\s*$`),
        { timeout: 20000 }
      )
        .closest('tr')
        .within(() => {
          cy.get('.order-item')
            .should('contain.text', productName)

          cy.get('.order-item')
            .should('contain.text', '1 kg')

          cy.get('td.num')
            .should('contain.text', '$6.50')

          cy.get('.status-badge')
            .invoke('text')
            .then((status) => {
              expect(status.trim().toLowerCase())
                .to.be.oneOf(['placed', 'reserved'])
            })
        })
    })
  })

  // E2E-12: Order completion and receipt.
  it('E2E-12: completes an order and verifies the receipt', () => {
    // Prepare an independent reserved order.
    createReservedOrder(
      buyerToken,
      storeId,
      productId
    ).then((orderId) => {
      // Log in as the seller.
      loginAs(sellerUsername)
      cy.visit('/seller')

      // Monitor the order completion request.
      cy.intercept('POST', `**/api/orders/${orderId}/complete`)
        .as('completeOrder')

            // Locate and complete the reserved order.
      cy.contains('h2', /^Orders$/)
        .closest('section')
        .contains(
          '.data-table tbody tr td:first-child',
          new RegExp(`^\\s*#${orderId}\\s*$`),
          { timeout: 20000 }
        )
        .closest('tr')
        .within(() => {
          cy.get('.status-badge')
            .should('contain.text', 'reserved')

          cy.get('.order-item')
            .should('contain.text', productName)

          cy.get('td.num')
            .should('contain.text', '$6.50')

          cy.contains('button', 'Complete Order').click()
        })

      cy.wait('@completeOrder')
        .its('response.statusCode')
        .should('eq', 200)

        // Verify completed status in the seller dashboard.
      cy.contains('h2', /^Orders$/)
        .closest('section')
        .contains(
          '.data-table tbody tr td:first-child',
          new RegExp(`^\\s*#${orderId}\\s*$`),
          { timeout: 20000 }
        )
        .closest('tr')
        .find('.status-badge')
        .should('contain.text', 'completed')

      // Switch to the buyer.
      loginAs(buyerUsername)
      cy.visit('/buyer')

      // Verify completed status in the buyer dashboard.
      cy.contains(
        '.data-table tbody tr td:first-child',
        new RegExp(`^\\s*#${orderId}\\s*$`),
        { timeout: 20000 }
      )
        .closest('tr')
        .find('.status-badge')
        .should('contain.text', 'completed')

      // Retrieve the receipt using the buyer's session token.
      cy.window().then((win) => {
        const session = JSON.parse(
          win.localStorage.getItem('farmers-market-session') || '{}'
        )

        expect(Boolean(session.token)).to.eq(true)

        cy.request({
          method: 'GET',
          url: `http://127.0.0.1:8001/api/orders/${orderId}/receipt`,
          headers: {
            Authorization: `Bearer ${session.token}`
          },
          log: false
        }).then(({ status, body }) => {
          expect(status).to.eq(200)
          expect(body.orderId).to.eq(orderId)
          expect(body.buyerName).to.eq(buyerUsername)
          expect(Number(body.totalAmount)).to.eq(6.50)
          expect(body.paymentStatus).to.eq('paid_at_pickup')
          expect(body.issuedAt).to.exist
          expect(body.items).to.have.length(1)
          expect(body.items[0].productName).to.eq(productName)
          expect(Number(body.items[0].quantity)).to.eq(1)
        })
      })
    })
  })

  // E2E-15: Review submission and persistence.
  it('E2E-15: submits a review and verifies persistence', () => {
    const comment = 'Fresh tomatoes and excellent service.'

    // Prepare an independent completed order.
    createReservedOrder(
      buyerToken,
      storeId,
      productId
    )
      .then((orderId) => {
        return completeOrder(sellerToken, orderId)
      })
      .then((orderId) => {
        loginAs(buyerUsername)
        cy.visit('/buyer')

        // Locate the completed order.
        cy.contains(
          '.data-table tbody tr td:first-child',
          new RegExp(`^\\s*#${orderId}\\s*$`),
          { timeout: 20000 }
        )
          .closest('tr')
          .within(() => {
            cy.get('.status-badge')
              .should('contain.text', 'completed')

            cy.contains('button', 'Leave a review').click()
          })

        // Complete the review form.
        cy.get('.review-form').within(() => {
          cy.get('input[name="review-rating"][value="5"]')
            .check({ force: true })

          cy.get('.star-label')
            .should('contain.text', '5 of 5')

          cy.get('textarea').type(comment)
        })

        // Submit the review.
        cy.intercept('POST', '**/api/reviews').as('submitReview')

        cy.get('.review-form')
          .contains('button', 'Post review')
          .click()

        cy.wait('@submitReview').then(({ request, response }) => {
          // Reviews belong to the order, not the store.
          expect(request.body.orderId).to.eq(orderId)
          expect(response?.statusCode).to.be.oneOf([200, 201])
          expect(response?.body.orderId).to.eq(orderId)
        })

        cy.get('.review-success')
          .should('contain.text', 'was posted.')

        // Reload to verify review persistence.
        cy.reload()

        cy.contains(
          '.data-table tbody tr td:first-child',
          new RegExp(`^\\s*#${orderId}\\s*$`),
          { timeout: 20000 }
        )
          .closest('tr')
          .within(() => {
            cy.get('.review-stars')
              .should(
                'have.attr',
                'aria-label',
                'You rated this store 5 out of 5'
              )

            cy.contains('button', 'Edit review').click()
          })

        // Verify the saved rating and comment.
        cy.get('.review-form').within(() => {
          cy.get('input[name="review-rating"][value="5"]')
            .should('be.checked')

          cy.get('textarea')
            .should('have.value', comment)

          cy.contains('button', 'Cancel').click()
        })
      })
  })

  // E2E-17: Order notifications and persistence.
  it('E2E-17: verifies order notifications and persistence', () => {
    // Prepare an independent completed order.
    createReservedOrder(
      buyerToken,
      storeId,
      productId
    )
      .then((orderId) => {
        return completeOrder(sellerToken, orderId)
      })
      .then((orderId) => {
        loginAs(buyerUsername)

        // Open the notifications page.
        cy.visit('/messages')
        cy.contains('h1', 'Notifications').should('be.visible')

        // Verify order placement notification.
        cy.contains(
          '.notification h2',
          `Order #${orderId} received`,
          { timeout: 20000 }
        )
          .closest('.notification')
          .within(() => {
            cy.get('.notification-message')
              .should('contain.text', 'has received')
              .and('contain.text', productName)
          })

        // Verify inventory reservation notification.
        cy.contains(
          '.notification h2',
          `Order #${orderId} confirmed`,
          { timeout: 20000 }
        )
          .closest('.notification')
          .within(() => {
            cy.get('.notification-message')
              .should('contain.text', 'reserved')
              .and('contain.text', productName)
          })

        // Verify order completion notification.
        cy.contains(
          '.notification h2',
          `Order #${orderId} complete`,
          { timeout: 20000 }
        )
          .closest('.notification')
          .within(() => {
            cy.get('.notification-message')
              .should('contain.text', 'thanks for picking up')
              .and('contain.text', productName)

            cy.get('.notification-time')
              .should('be.visible')
          })

        // Verify notification persistence after reload.
        cy.reload()

        cy.contains(
          '.notification h2',
          `Order #${orderId} complete`,
          { timeout: 20000 }
        ).should('be.visible')

        cy.contains(
          '.notification h2',
          `Order #${orderId} confirmed`,
          { timeout: 20000 }
        ).should('be.visible')

        cy.contains(
          '.notification h2',
          `Order #${orderId} received`,
          { timeout: 20000 }
        ).should('be.visible')
      })
  })
})