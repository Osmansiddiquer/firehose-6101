; This one needs lists, but not map, filter or reduce.
(begin
  (define (countdown n)
    (if (< n 0)
      ()
      (cons n (countdown (- n 1)))
    )
  )
  (list (countdown 3) (length (countdown 9)))
)
