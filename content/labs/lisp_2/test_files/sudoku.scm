; Solves small Sudokus with 6 rows and 6 columns. Every row, every column and
; every box (2 rows and 3 columns) has the numbers from 1 to 6. A 0 is empty.
; It needs map, filter and reduce. If there is no solution, the result is ().
(begin
  (define (range start stop)
    (if (>= start stop) () (cons start (range (+ start 1) stop))))

  (define (in? value link)
    (reduce (lambda (found other) (or found (equal? value other))) link #f))

  ; The biggest multiple of size that is not bigger than n.
  (define (round-down n size)
    (if (< n size) 0 (+ size (round-down (- n size) size))))

  (define (get board row column) (list-ref (list-ref board row) column))

  (define (replace link index value)
    (if (equal? index 0)
      (cons value (cdr link))
      (cons (car link) (replace (cdr link) (- index 1) value))))

  (define (put board row column value)
    (replace board row (replace (list-ref board row) column value)))

  (define (column-values board column)
    (map (lambda (row) (list-ref row column)) board))

  (define (box-values board row column)
    (let ((top (round-down row 2)) (left (round-down column 3)))
      (reduce append
        (map (lambda (r) (map (lambda (c) (get board r c)) (range left (+ left 3))))
             (range top (+ top 2)))
        ())))

  (define (choices board row column)
    (let ((used (append (list-ref board row)
                        (column-values board column)
                        (box-values board row column))))
      (filter (lambda (n) (not (in? n used))) (range 1 7))))

  (define (solve-from board row column)
    (if (equal? row 6)
      board
      (if (equal? column 6)
        (solve-from board (+ row 1) 0)
        (if (> (get board row column) 0)
          (solve-from board row (+ column 1))
          (try board row column (choices board row column))))))

  (define (try board row column numbers)
    (if (equal? numbers ())
      ()
      (let ((solution (solve-from (put board row column (car numbers)) row (+ column 1))))
        (if (equal? solution ())
          (try board row column (cdr numbers))
          solution))))

  (define (solve board) (solve-from board 0 0))
)
