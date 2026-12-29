(begin
  (define (between low high) (lambda (n) (and (<= low n) (<= n high))))
  (filter (between -2 6) (list 9 6 -3 -2 0 7 5.5))
)
