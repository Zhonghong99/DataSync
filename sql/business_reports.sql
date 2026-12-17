-- Calendar month of placement. Revenue is exact in Malaysian sen.
SELECT substr(order_date, 1, 7) AS order_month,
       count(*) AS order_volume,
       sum(CASE WHEN order_status = 'Completed'
                THEN quantity * price_sen ELSE 0 END) AS revenue_sen
FROM orders
GROUP BY order_month
ORDER BY order_month;
