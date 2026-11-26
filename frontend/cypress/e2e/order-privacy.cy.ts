import {
  createSeller,
  createBuyer,
  createListing,
  loginAs,
  createReservedOrder,
  completeOrder
} from '../support/commands'

describe('Order privacy', () => {
  let ownerUsername: string
  let secondBuyerUsername: string
  let productName: string
  let orderId: number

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

    // Create a seller and product.
    createSeller().then((seller) => {
      createListing(
        seller.token,
        seller.storeId,
        'Tomatoes',
        6.50,
        10
      ).then((product) => {
        productName = product.productName

        // Create the rightful owner of the order.
        createBuyer().then((buyer) => {
          ownerUsername = buyer.username

          // Create and complete an independent order.
          createReservedOrder(
            buyer.token,
            seller.storeId,
            product.productId
          ).then((id) => {
            completeOrder(seller.token, id)
              .then((completedOrderId) => {
                orderId = completedOrderId
              })
          })
        })
      })
    })

    // Create another buyer who does not own the order.
    createBuyer().then((buyer) => {
      secondBuyerUsername = buyer.username
    })
  })

  it('E2E-10: prevents buyers from accessing another buyers order', () => {
    // Log in as the second buyer.
    loginAs(secondBuyerUsername)

    // Verify the second buyer cannot retrieve the owner's order.
    cy.intercept('GET', '**/api/orders')
      .as('secondBuyerOrders')

    cy.visit('/buyer')

    cy.wait('@secondBuyerOrders').then(({ response }) => {
      expect(response?.statusCode).to.eq(200)

      const orders = response?.body

      expect(orders).to.be.an('array')

      expect(
        orders.some((order: { orderId: number }) =>
          order.orderId === orderId
        )
      ).to.eq(false)
    })

    // Verify the order is not displayed in the dashboard.
    cy.contains('h2', /^Orders$/)
      .should('be.visible')
      .closest('section')
      .contains(
        '.data-table tbody tr td:first-child',
        new RegExp(`^\\s*#${orderId}\\s*$`)
      )
      .should('not.exist')

    // Attempt direct API access as the second buyer.
    cy.window().then((win) => {
      const session = JSON.parse(
        win.localStorage.getItem('farmers-market-session') || '{}'
      )

      expect(Boolean(session.token)).to.eq(true)

      cy.request({
        method: 'GET',
        url: `http://127.0.0.1:8001/api/orders/${orderId}`,
        headers: {
          Authorization: `Bearer ${session.token}`
        },
        failOnStatusCode: false,
        log: false
      }).then(({ status }) => {
        expect(status).to.eq(403)
      })
    })

    // Switch to the rightful owner.
    loginAs(ownerUsername)

    // Verify the owner can see the completed order.
    cy.visit('/buyer')

    cy.contains('h2', /^Orders$/)
      .closest('section')
      .contains(
        '.data-table tbody tr td:first-child',
        new RegExp(`^\\s*#${orderId}\\s*$`),
        { timeout: 20000 }
      )
      .closest('tr')
      .within(() => {
        cy.get('.order-item')
          .should('contain.text', productName)

        cy.get('.status-badge')
          .should('contain.text', 'completed')
      })

    // Verify direct API access is allowed for the owner.
    cy.window().then((win) => {
      const session = JSON.parse(
        win.localStorage.getItem('farmers-market-session') || '{}'
      )

      expect(Boolean(session.token)).to.eq(true)

      cy.request({
        method: 'GET',
        url: `http://127.0.0.1:8001/api/orders/${orderId}`,
        headers: {
          Authorization: `Bearer ${session.token}`
        },
        log: false
      }).then(({ status, body }) => {
        expect(status).to.eq(200)
        expect(body.orderId).to.eq(orderId)
        expect(body.buyerName).to.eq(ownerUsername)
        expect(body.status).to.eq('completed')
      })
    })
  })
})