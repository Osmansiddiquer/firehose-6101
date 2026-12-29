(define numbers (list 5 -2 3 -7 0))  ; => (5 -2 3 -7 0)
(reduce + (map (lambda (n) (* n n)) (filter (lambda (n) (< n 0)) numbers)) 0)  ; => 53
(reduce * (map (lambda (n) (+ n 1)) (filter (lambda (n) (> n 0)) numbers)) 1)  ; => 24
numbers  ; => (5 -2 3 -7 0)
(define (any f link) (reduce (lambda (a b) (or a b)) (map f link) #f))  ; => something
(if (any (lambda (n) (equal? n 3)) numbers) 1 0)  ; => 1
(if (any (lambda (n) (equal? n 4)) numbers) 1 0)  ; => 0
