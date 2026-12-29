(length (append (list 1 2) (list-ref (list (list 3) (list 4 5 6)) 1) (cdr (list 7 8))))  ; => 6
(define (last link) (list-ref link (- (length link) 1)))  ; => something
(last (list 4 8 15))  ; => 15
(last (append (list 1) (list (list 2 3))))  ; => (2 3)
(define (reverse link) (if (equal? link ()) () (append (reverse (cdr link)) (list (car link)))))  ; => something
(reverse (list 1 2 3 4 5))  ; => (5 4 3 2 1)
