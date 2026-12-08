# ============================================================
# Statistiques a partir de sortie de allgfopoint_test.f
#
# Version modifiee :
# - PNG = 811 x 402 pixels
# - resolution = 300 dpi
# - pas de legende integree dans quilt.plot()
# - legende dans une zone graphique separee
# - gestion explicite des marges
# ============================================================


# ------------------------------------------------------------
# LIBRARIES
# ------------------------------------------------------------

library(fields)
library(gplots,
        lib.loc="/home/mf/dp/mpma/aoufl/R/x86_64-pc-linux-gnu-library/3.6/")
library(RColorBrewer)
library(sp)
library(mapdata)
library(maps)


# ------------------------------------------------------------
# PARAMETERS
# ------------------------------------------------------------

# Resolution des donnees dans le plot (deg)
res <- 0.7

# Taille des PNG en pixels
pwidth  <- 2811
pheight <- 2402

# Resolution PNG
png_res <- 600


# ------------------------------------------------------------
# COLOUR SCALES
# ------------------------------------------------------------

# Bias : en cm
Min_biais <- -0.8
Max_biais <-0.8
nbcol_biais <- 30

# Scatter Index : en %
Min_si <- 2
Max_si <- 22
nbcol_si <- 18


# ------------------------------------------------------------
# READ DATA
# ------------------------------------------------------------

donn <- read.table(
  "testcheck",
  header = FALSE,
  dec = "."
)


# ------------------------------------------------------------
# COLUMN NAMES
# ------------------------------------------------------------

colnames(donn) <- c(
  "lon",
  "lat",
  "bias_mod1",
  "bias_mod2",
  "Vent",
  "model_mod1",
  "model_mod2",
  "obs"
)


# ------------------------------------------------------------
# FILTER DATA
# ------------------------------------------------------------

donn <- donn[
  donn$model_mod1 > 0.5 &
  donn$model_mod1 < 12 &
  donn$model_mod2 > 0.5 &
  donn$model_mod2 < 12 &
  donn$obs        > 0.5 &
  donn$obs        < 12,
]


# ------------------------------------------------------------
# REMOVE OUTLIERS
# ------------------------------------------------------------

cat("\n% donnees aberrantes\n")

hsmin <- apply(
  abs(donn[, c("bias_mod1", "bias_mod2")]),
  1,
  min
)

pct_outliers <- sum(hsmin > 3, na.rm = TRUE) /
                sum(!is.na(hsmin))

print(pct_outliers)

donn <- donn[
  !is.na(hsmin) &
  hsmin <= 3,
]


# ------------------------------------------------------------
# BASIC STATISTICS
# ------------------------------------------------------------

cat("\nPopulation\n")
print(nrow(donn))


cat("\nBiais des modeles\n")

print(
  round(
    sapply(
      donn[, c("bias_mod1", "bias_mod2")],
      mean,
      na.rm = TRUE
    ),
    2
  )
)


cat("\nRMSE\n")

print(
  round(
    sqrt(
      sapply(
        donn[, c("bias_mod1", "bias_mod2")]^2,
        mean,
        na.rm = TRUE
      )
    ),
    3
  )
)


cat("\nRMSE (%)\n")

print(
  round(
    sqrt(
      sapply(
        donn[, c("bias_mod1", "bias_mod2")]^2,
        mean,
        na.rm = TRUE
      )
    ) /
    mean(donn$obs, na.rm = TRUE),
    3
  )
)


cat("\nCorrelation\n")

print(
  round(
    sapply(
      donn[, c("model_mod1", "model_mod2")],
      function(x) cor(
        x,
        donn$obs,
        use = "complete.obs"
      )
    ),
    3
  )
)


cat("\nScatter Index\n")

print(
  round(
    sapply(
      donn[, c("bias_mod1", "bias_mod2")],
      sd,
      na.rm = TRUE
    ) /
    mean(donn$obs, na.rm = TRUE),
    3
  )
)


# ============================================================
# SCATTER PLOTS
# ============================================================

# ------------------------------------------------------------
# Maximum value for axes
# ------------------------------------------------------------

maxhs <- trunc(
  max(
    donn$model_mod1,
    donn$model_mod2,
    donn$obs,
    na.rm = TRUE
  )
) + 2


# ------------------------------------------------------------
# 2D HISTOGRAMS
# ------------------------------------------------------------

h1 <- hist2d(
  data.frame(
    obs = donn$obs,
    model = donn$model_mod1
  ),
  nbins = 30,
  col = tim.colors(25),
  FUN = function(x) log(length(x)),
  xlim = c(0, maxhs),
  ylim = c(0, maxhs),
  same.scale = TRUE
)


h2 <- hist2d(
  data.frame(
    obs = donn$obs,
    model = donn$model_mod2
  ),
  nbins = 30,
  col = tim.colors(25),
  FUN = function(x) log(length(x)),
  xlim = c(0, maxhs),
  ylim = c(0, maxhs),
  same.scale = TRUE
)


maxfreq <- round(
  exp(
    max(
      h1$counts,
      h2$counts,
      na.rm = TRUE
    )
  ),
  0
) + 1


pal <- exp(
  seq(
    log(1),
    log(maxfreq),
    length.out = 26
  )
)


# ------------------------------------------------------------
# FUNCTION FOR SCATTER PLOTS
# ------------------------------------------------------------

make_scatter <- function(
    filename,
    model_column,
    model_name,
    hist_object
) {

  png(
    filename,
    width = pwidth,
    height = pheight,
    units = "px",
    res = png_res
  )


  # ----------------------------------------------------------
  # IMPORTANT:
  #
  # Main plot on the left
  # Legend on the right
  #
  # This avoids image.plot trying to use the plot margins.
  # ----------------------------------------------------------

  layout(
    matrix(
      c(1, 2),
      nrow = 1,
      ncol = 2
    ),
    widths = c(4.5, 1)
  )


  # ----------------------------------------------------------
  # MAIN SCATTER PLOT
  # ----------------------------------------------------------

  par(
    mar = c(4, 4, 2, 1)
  )


  hist2d(
    data.frame(
      donn$obs,
      donn[[model_column]]
    ),
    nbins = 30,
    col = tim.colors(25),
    FUN = function(x) log(length(x)),
    xlim = c(0, maxhs),
    ylim = c(0, maxhs),
    same.scale = TRUE,
    xlab = "Altimeter wave height (m)",
    ylab = paste0(model_name, " (m)"),
    add.legend = FALSE
  )


  # 1:1 line
  abline(
    a = 0,
    b = 1,
    col = "black",
    lwd = 1.5
  )


  # ----------------------------------------------------------
  # ORTHOGONAL REGRESSION
  # ----------------------------------------------------------

  orth <- prcomp(
    cbind(
      donn$obs,
      donn[[model_column]]
    ),
    center = TRUE,
    scale. = FALSE
  )


  slope <- orth$rotation[2, 1] /
           orth$rotation[1, 1]


  interc <- orth$center[2] -
            slope * orth$center[1]


  cat("\n")
  cat(model_name, "\n")

  cat("Slope\n")
  print(slope)

  cat("Intercept\n")
  print(interc)


  abline(
    a = interc,
    b = slope,
    col = "red",
    lwd = 1.5
  )


  # ----------------------------------------------------------
  # LEGEND PANEL
  # ----------------------------------------------------------

  par(
    mar = c(4, 1, 2, 3)
  )


  image.plot(
    hist_object,
    col = tim.colors(25),
    breaks = log(pal),
    attr = 1,
    legend.only = TRUE,
    zlim = c(0, log(maxfreq)),
    horizontal = FALSE,
    nlevel = 25,
    axis.args = list(
      cex.axis = 0.8,
      at = log(
        pal[
          seq(
            1,
            length(pal),
            by = 5
          )
        ]
      ),
      labels = round(
        pal[
          seq(
            1,
            length(pal),
            by = 5
          )
        ]
      )
    ),
    legend.width = 1.2
  )


  dev.off()
}


# ------------------------------------------------------------
# SCATTER MOD1
# ------------------------------------------------------------

make_scatter(
  filename = "scatter_mod1.png",
  model_column = "model_mod1",
  model_name = "Model1",
  hist_object = h1
)


# ------------------------------------------------------------
# SCATTER MOD2
# ------------------------------------------------------------

make_scatter(
  filename = "scatter_mod2.png",
  model_column = "model_mod2",
  model_name = "Model2",
  hist_object = h2
)


# ============================================================
# GEOGRAPHICAL STATISTICS
# ============================================================


# ------------------------------------------------------------
# Longitude conversion
# ------------------------------------------------------------

donn$lon[donn$lon > 180] <-
  donn$lon[donn$lon > 180] - 360


# Round coordinates
donn$lon <- round(donn$lon, 3)
donn$lat <- round(donn$lat, 3)


# ------------------------------------------------------------
# Number of observations
# ------------------------------------------------------------

donn$count <- 1


# ------------------------------------------------------------
# AGGREGATION
# ------------------------------------------------------------

moy_mod1 <- aggregate(
  bias_mod1 ~ lon + lat,
  data = donn,
  FUN = sd,
  na.rm = TRUE
)

names(moy_mod1)[3] <- "sd1"


moy_mod2 <- aggregate(
  bias_mod2 ~ lon + lat,
  data = donn,
  FUN = sd,
  na.rm = TRUE
)

names(moy_mod2)[3] <- "sd2"


biais_mod1 <- aggregate(
  bias_mod1 ~ lon + lat,
  data = donn,
  FUN = mean,
  na.rm = TRUE
)

names(biais_mod1)[3] <- "b1"


biais_mod2 <- aggregate(
  bias_mod2 ~ lon + lat,
  data = donn,
  FUN = mean,
  na.rm = TRUE
)

names(biais_mod2)[3] <- "b2"


moy_obs <- aggregate(
  obs ~ lon + lat,
  data = donn,
  FUN = mean,
  na.rm = TRUE
)

names(moy_obs)[3] <- "obs"


compt <- aggregate(
  count ~ lon + lat,
  data = donn,
  FUN = sum,
  na.rm = TRUE
)

names(compt)[3] <- "npts"


# ------------------------------------------------------------
# MERGE ALL GRIDS BY LON/LAT
# ------------------------------------------------------------

geo <- merge(
  moy_obs,
  biais_mod1,
  by = c("lon", "lat")
)

geo <- merge(
  geo,
  biais_mod2,
  by = c("lon", "lat")
)

geo <- merge(
  geo,
  moy_mod1,
  by = c("lon", "lat")
)

geo <- merge(
  geo,
  moy_mod2,
  by = c("lon", "lat")
)

geo <- merge(
  geo,
  compt,
  by = c("lon", "lat")
)


# ------------------------------------------------------------
# SCATTER INDEX
#
# SI = standard deviation of bias / mean observation
# ------------------------------------------------------------

geo$si1 <- geo$sd1 / geo$obs
geo$si2 <- geo$sd2 / geo$obs


# ------------------------------------------------------------
# CONVERT TO DISPLAY UNITS
# ------------------------------------------------------------

# Bias: m -> cm
#geo$b1 <- 100 * geo$b1
#geo$b2 <- 100 * geo$b2

# Bias: m -> cm
geo$b1 <- geo$b1
geo$b2 <- geo$b2

# Scatter Index: fraction -> %
geo$si1 <- 100 * geo$si1
geo$si2 <- 100 * geo$si2


# ------------------------------------------------------------
# REMOVE INVALID VALUES
# ------------------------------------------------------------

geo_b1 <- geo[
  is.finite(geo$b1),
]

geo_b2 <- geo[
  is.finite(geo$b2),
]

geo_si1 <- geo[
  is.finite(geo$si1),
]

geo_si2 <- geo[
  is.finite(geo$si2),
]


# ------------------------------------------------------------
# SPATIAL OBJECT
# ------------------------------------------------------------

coordinates(geo_b1) <- c(
  "lon",
  "lat"
)

coordinates(geo_b2) <- c(
  "lon",
  "lat"
)

coordinates(geo_si1) <- c(
  "lon",
  "lat"
)

coordinates(geo_si2) <- c(
  "lon",
  "lat"
)


# ============================================================
# COLOUR PALETTES
# ============================================================


# ------------------------------------------------------------
# BIAS
# ------------------------------------------------------------

tik_bias <- seq(
  Min_biais,
  Max_biais,
  length.out = nbcol_biais + 1
)


colors_bias <- brewer.pal(
  10,
  "RdBu"
)

mypal_bias <- colorRampPalette(
  colors_bias
)

col_bias <- rev(
  mypal_bias(nbcol_biais)
)


# ------------------------------------------------------------
# SCATTER INDEX
# ------------------------------------------------------------

tik_si <- seq(
  Min_si,
  Max_si,
  length.out = nbcol_si + 1
)

#col_si <- tim.colors(
#  nbcol_si
#)

#col_si <- hcl.colors(
#  nbcol_si,
#  "magma"
#)

col_si <- rev(viridisLite::magma(nbcol_si))

# ============================================================
# FUNCTION FOR GEOGRAPHICAL MAPS
# ============================================================

make_map <- function(
    filename,
    spatial_object,
    variable,
    colours,
    breaks,
    zlim,
    legend_label
) {


  png(
    filename,
    width = pwidth,
    height = pheight,
    units = "px",
    res = png_res
  )


  # ----------------------------------------------------------
  # IMPORTANT:
  #
  # Two independent plotting regions:
  #
  # left  = map
  # right = legend
  #
  # quilt.plot DOES NOT draw its own legend.
  # ----------------------------------------------------------

  layout(
    matrix(
      c(1, 2),
      nrow = 1,
      ncol = 2
    ),
    widths = c(4.8, 1)
  )


  # ----------------------------------------------------------
  # MAP
  # ----------------------------------------------------------

  par(
    mar = c(3, 3, 2, 1)
  )


  quilt.plot(
    coordinates(spatial_object),
    variable,
    col = colours,
    breaks = breaks,
    zlim = zlim,
    axes = TRUE,
    add.legend = FALSE,
    na.rm = TRUE
  )


  # ----------------------------------------------------------
  # WORLD MAP
  # ----------------------------------------------------------

  map(
    "worldHires",
    add = TRUE,
    col = "black",
    fill = FALSE
  )


  # ----------------------------------------------------------
  # LEGEND
  # ----------------------------------------------------------

  par(
    mar = c(3, 1, 2, 1)
  )


  image.plot(
    zlim = zlim,
    col = colours,
    breaks = breaks,
    legend.only = TRUE,
    vertical = TRUE,
    horizontal = FALSE,
    smallplot=c(0.975,0.995,0.15,0.9),
    nlevel = length(colours),
    legend.lab = legend_label,
    legend.line = 2,
    legend.width = 1.2,
    axis.args = list(
      cex.axis = 0.75
    ),
    tick_positions <- pretty(zlim, n = 5)
  )


  dev.off()
}

# ============================================================
# BIAS MOD1
# ============================================================

make_map(
  filename = "biais_mod1.png",
  spatial_object = geo_b1,
  variable = geo_b1$b1,
  colours = col_bias,
  breaks = tik_bias,
  zlim = c(
    Min_biais,
    Max_biais
  ),
  legend_label = "Bias (m)"
)


# ============================================================
# BIAS MOD2
# ============================================================

make_map(
  filename = "biais_mod2.png",
  spatial_object = geo_b2,
  variable = geo_b2$b2,
  colours = col_bias,
  breaks = tik_bias,
  zlim = c(
    Min_biais,
    Max_biais
  ),
  legend_label = "Bias (m)"
)


# ============================================================
# SI MOD1
# ============================================================

make_map(
  filename = "si_mod1.png",
  spatial_object = geo_si1,
  variable = geo_si1$si1,
  colours = col_si,
  breaks = tik_si,
  zlim = c(
    Min_si,
    Max_si
  ),
  legend_label = "SI (%)"
)


# ============================================================
# SI MOD2
# ============================================================

make_map(
  filename = "si_mod2.png",
  spatial_object = geo_si2,
  variable = geo_si2$si2,
  colours = col_si,
  breaks = tik_si,
  zlim = c(
    Min_si,
    Max_si
  ),
  legend_label = "SI (%)"
)


# ============================================================
# END
# ============================================================

cat("\n")
cat("====================================================\n")
cat("Plots successfully generated.\n")
cat("====================================================\n")

