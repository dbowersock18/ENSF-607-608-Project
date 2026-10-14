/*

*/

-- Listing Table
CREATE TABLE listings (
    id INT NOT NULL AUTO_INCREMENT,
    product VARCHAR(200) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    unit VARCHAR(20) NOT NULL,
    quantity DECIMAL(10, 3) NOT NULL DEFAULT 0,

    PRIMARY KEY (id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;
