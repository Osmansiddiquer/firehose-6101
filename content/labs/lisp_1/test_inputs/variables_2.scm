(define price 40)  ; => 40
(define total-cost (define with_tax (+ price (/ price 8))))  ; => 45.0
with_tax  ; => 45.0
total-cost  ; => 45.0
(- total-cost price with_tax)  ; => -40.0
price  ; => 40
