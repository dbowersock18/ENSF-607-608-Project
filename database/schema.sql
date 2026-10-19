/*
Create SQL table
*/

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(32) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    email VARCHAR(255) NULL UNIQUE,
    role VARCHAR(10) NOT NULL DEFAULT 'buyer',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_users_role
        CHECK (role IN ('buyer', 'seller'))
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;


CREATE TABLE addresses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    owner_user_id INT NOT NULL,
    street VARCHAR(255) NOT NULL,
    city VARCHAR(100) NOT NULL,
    province VARCHAR(20) NOT NULL DEFAULT 'AB',
    postal_code VARCHAR(10) NULL,
    country VARCHAR(20) NOT NULL DEFAULT 'Canada',

    CONSTRAINT fk_addresses_user
        FOREIGN KEY (owner_user_id) REFERENCES users(id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;


CREATE TABLE buyers (
    user_id INT PRIMARY KEY,
    address_id INT NULL,

    CONSTRAINT fk_buyers_user
        FOREIGN KEY (user_id) REFERENCES users(id),

    CONSTRAINT fk_buyers_address
        FOREIGN KEY (address_id) REFERENCES addresses(id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;


CREATE TABLE sellers (
    user_id INT PRIMARY KEY,
    display_name VARCHAR(100) NULL,
    address_id INT NULL,

    CONSTRAINT fk_sellers_user
        FOREIGN KEY (user_id) REFERENCES users(id),

    CONSTRAINT fk_sellers_address
        FOREIGN KEY (address_id) REFERENCES addresses(id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;


CREATE TABLE listings (
    id INT NOT NULL AUTO_INCREMENT,
    product VARCHAR(200) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    unit VARCHAR(20) NOT NULL,
    quantity DECIMAL(10, 3) NOT NULL DEFAULT 0,

    PRIMARY KEY (id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;
