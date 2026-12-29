; The game from the Mice-sleeper lab, for boards with any number of dimensions.
; It needs map, filter and reduce.
;
; (new-game dims mice) makes a game. It is a list of three functions:
;   the first shows the numbers on the board (-1 is a mouse),
;   the second reveals a bed, and returns how many beds were revealed,
;   the third tells whether all beds without a mouse are revealed.
(begin
  (define (range start stop)
    (if (>= start stop) () (cons start (range (+ start 1) stop))))

  (define (concatenate lists) (reduce append lists ()))

  (define (make-board dims value)
    (if (equal? dims ())
      value
      (map (lambda (i) (make-board (cdr dims) value)) (range 0 (car dims)))))

  (define (look board spot)
    (if (equal? spot ())
      board
      (look (list-ref board (car spot)) (cdr spot))))

  (define (replace link index value)
    (if (equal? index 0)
      (cons value (cdr link))
      (cons (car link) (replace (cdr link) (- index 1) value))))

  (define (place board spot value)
    (if (equal? spot ())
      value
      (replace board (car spot) (place (list-ref board (car spot)) (cdr spot) value))))

  ; All the spots that are at most one step away, and on the board.
  (define (around spot dims)
    (if (equal? dims ())
      (list ())
      (let ((others (around (cdr spot) (cdr dims)))
            (steps (filter (lambda (i) (and (>= i 0) (< i (car dims))))
                           (map (lambda (d) (+ (car spot) d)) (list -1 0 1)))))
        (concatenate
          (map (lambda (i) (map (lambda (rest) (cons i rest)) others)) steps)))))

  ; Put a mouse on the board, and count it in the numbers around it.
  (define (add-mouse dims)
    (lambda (board mouse)
      (reduce
        (lambda (board spot)
          (let ((number (look board spot)))
            (if (equal? number -1) board (place board spot (+ number 1)))))
        (around mouse dims)
        (place board mouse -1))))

  (define (count-hidden numbers shown dims)
    (if (equal? dims ())
      (if (or shown (equal? numbers -1)) 0 1)
      (reduce + (map (lambda (i)
                       (count-hidden (list-ref numbers i) (list-ref shown i) (cdr dims)))
                     (range 0 (car dims)))
              0)))

  (define (new-game dims mice)
    (let ((numbers (reduce (add-mouse dims) mice (make-board dims 0)))
          (shown (make-board dims #f)))
      (begin
        (define (reveal spot)
          (if (look shown spot)
            0
            (begin
              (set! shown (place shown spot #t))
              (if (equal? (look numbers spot) 0)
                (reduce + (map reveal (around spot dims)) 1)
                1))))
        (list
          (lambda () numbers)
          reveal
          (lambda () (equal? (count-hidden numbers shown dims) 0))))))
)
