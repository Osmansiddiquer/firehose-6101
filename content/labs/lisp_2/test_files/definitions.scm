; Some useful functions, as one expression.
(begin
  (define (fib-from a b steps)       ; two neighbors, and how many steps to go
    (if (equal? steps 0)
      a
      (fib-from b (+ a b) (- steps 1))
    )
  )
  (define (fib n) (fib-from 0 1 n))
  (define (cube n) (* n n n))
)
