# First purchase

Who: a visitor who arrived from a link a friend shared
Goal: buy one item without creating an account

## Steps

| step | screen | the user | done when |
|---|---|---|---|
| browse | / | scans the products | opens one product |
| product | /products/[id] | checks price and stock | adds it to the cart |
| checkout | /checkout | reviews the item and pays | sees the order page |
| confirmed | /orders/[id] | reads the order number | leaves or keeps shopping |

## Data

| step | data | when | why |
|---|---|---|---|
| browse | product list | cached | the catalog changes a few times a day; every visitor sees the same list |
| product | stock count | now | |
| checkout | item and total | now | |
| checkout | payment result | now | |
| confirmed | order summary | now | |
| confirmed | confirmation email | later | sending mail must not make the payment page wait or fail |
